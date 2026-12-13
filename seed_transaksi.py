"""Tambahkan nota fiktif P14 tanpa mengganti data atau akun yang sudah ada."""
from argparse import ArgumentParser
from calendar import monthrange
from contextlib import closing
from datetime import date, timedelta
import json
from pathlib import Path
from random import Random
import sqlite3

import database as db

JUMLAH_NOTA = 200
NOTA_MASUK = 40
PREFIX_NOTA = 'SIM-P14-N'
# Satu dari setiap 20 nota keluar (mulai urutan ke-11) dibatalkan Kepala agar data memuat transaksi batal.
BATAL_SETIAP, BATAL_MULAI = 20, 10
ALASAN_BATAL = ('Salah pilih unit penerima', 'Jumlah barang salah input', 'Nota tercatat ganda')
PRODUK = (
    ('Kertas', 'Kertas A4 80 gsm', 'rim', 62500, 12),
    ('Kertas', 'Kertas F4 70 gsm', 'rim', 58000, 10),
    ('Alat Tulis', 'Pulpen Hitam', 'buah', 4500, 20),
    ('Alat Tulis', 'Spidol Papan', 'buah', 9500, 16),
    ('Alat Tulis', 'Stabilo Kuning', 'buah', 7500, 10),
    ('Pengarsipan', 'Map Plastik', 'buah', 4000, 18),
    ('Pengarsipan', 'Binder Clip 32 mm', 'kotak', 14000, 8),
    ('Pengarsipan', 'Ordner A4', 'buah', 28500, 10),
)
PEMASOK = ('Simulasi Pemasok Kertas', 'Simulasi Pemasok Alat Tulis', 'Simulasi Pemasok Arsip')
UNIT = ('Simulasi Akademik', 'Simulasi Keuangan', 'Simulasi Umum',
        'Simulasi Kemahasiswaan', 'Simulasi Perpustakaan', 'Simulasi Laboratorium')


def awal_tiga_bulan(akhir):
    tahun, indeks_bulan = divmod(akhir.year * 12 + akhir.month - 1 - 3, 12)
    bulan = indeks_bulan + 1
    return date(tahun, bulan, min(akhir.day, monthrange(tahun, bulan)[1]))


def _cadangkan(tujuan):
    tujuan = Path(tujuan).resolve()
    tujuan.parent.mkdir(parents=True, exist_ok=True)
    tujuan.open('xb').close()  # Tolak menimpa cadangan lama.
    try:
        uri = db.DB_PATH.resolve().as_uri() + '?mode=ro'
        with closing(sqlite3.connect(uri, uri=True)) as src, closing(sqlite3.connect(tujuan)) as dst:
            src.backup(dst)
            if dst.execute('PRAGMA quick_check').fetchone()[0] != 'ok':
                raise RuntimeError('Cadangan tidak lolos pemeriksaan SQLite.')
    except BaseException:
        tujuan.unlink(missing_ok=True)
        raise


def _buat_barang(conn):
    id_kategori = {}
    barang = []
    for i, (kelompok, nama, satuan, harga, minimum) in enumerate(PRODUK, 1):
        if kelompok not in id_kategori:
            label = f'Simulasi {kelompok}'
            conn.execute('INSERT INTO kategori (nama_kategori) VALUES (?) '
                         'ON CONFLICT(nama_kategori) DO NOTHING', (label,))
            id_kategori[kelompok] = conn.execute(
                'SELECT id_kategori FROM kategori WHERE nama_kategori = ?', (label,)
            ).fetchone()[0]
        cur = conn.execute('''
            INSERT INTO barang (kode_barang, nama_barang, id_kategori, satuan, harga, stok_minimum)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (f'SIM-P14-B{i:02d}', nama, id_kategori[kelompok], satuan, harga, minimum))
        barang.append(cur.lastrowid)
    return barang


def isi_transaksi(akhir, *, cadangan=None):
    """Satu transaksi SQLite untuk seluruh seed; cegah pengulangan kode yang sama."""
    if not db.DB_PATH.is_file():
        raise FileNotFoundError('Siapkan atk.db dan akun Kepala terlebih dahulu.')
    awal = awal_tiga_bulan(akhir)
    rng = Random(140200)
    posisi_masuk = {i * JUMLAH_NOTA // NOTA_MASUK for i in range(NOTA_MASUK)}
    with db.koneksi() as conn:
        conn.execute('BEGIN IMMEDIATE')
        if conn.execute('SELECT 1 FROM nota WHERE kode_nota GLOB ? LIMIT 1', (PREFIX_NOTA+'*',)).fetchone():
            raise ValueError('Batch simulasi SIM-P14 sudah ada; tidak ada transaksi baru.')
        kepala = conn.execute("SELECT MIN(id_pengguna) FROM pengguna WHERE peran='kepala' AND aktif=1").fetchone()[0]
        petugas = conn.execute("SELECT MIN(id_pengguna) FROM pengguna WHERE peran='petugas' AND aktif=1").fetchone()[0]
        db.wajib_peran(conn, kepala, 'kepala')
        if cadangan is not None:
            _cadangkan(cadangan)
        barang = _buat_barang(conn)
        stok = dict.fromkeys(barang, 0)
        for i in range(JUMLAH_NOTA):
            tanggal = awal + timedelta(days=(akhir-awal).days * i // (JUMLAH_NOTA-1))
            if i in posisi_masuk:
                jenis, pihak, pelaku = 'masuk', rng.choice(PEMASOK), kepala
                pilihan = barang if i == 0 else rng.sample(barang, rng.randint(3, 5))
                rentang = (45, 65) if i == 0 else (18, 38)
                rincian = [(b, rng.randint(*rentang)) for b in pilihan]
            else:
                jenis, pihak, pelaku = 'keluar', rng.choices(UNIT, weights=(5, 3, 4, 2, 2, 2))[0], petugas or kepala
                tersedia = [b for b, s in stok.items() if s > 0]
                pilihan = rng.sample(tersedia, min(len(tersedia), rng.randint(2, 5)))
                rincian = [(b, rng.randint(1, min(stok[b], 8))) for b in pilihan]
            kode, tanggal_iso, pihak = db.periksa_isi_nota(
                f'{PREFIX_NOTA}{i+1:03d}', jenis, tanggal, pihak, rincian)
            id_nota = conn.execute('''
                INSERT INTO nota (kode_nota, jenis, tanggal, pihak, dibuat_oleh)
                VALUES (?, ?, ?, ?, ?)
            ''', (kode, jenis, tanggal_iso, pihak, pelaku)).lastrowid
            for item, jumlah in rincian:
                db._simpan_satu_baris(conn, id_nota, jenis, item, jumlah)
                stok[item] += jumlah if jenis == 'masuk' else -jumlah
        # Nota keluar dibatalkan setelah semua nota dibuat. Pembatalan mengembalikan
        # stok, jadi pilihan barang pada nota-nota sebelumnya tidak terpengaruh.
        keluar = conn.execute('''
            SELECT id_nota, tanggal FROM nota
            WHERE kode_nota GLOB ? AND jenis = 'keluar' ORDER BY kode_nota
        ''', (PREFIX_NOTA+'*',)).fetchall()
        for urutan, (id_nota, tanggal_nota) in enumerate(keluar[BATAL_MULAI::BATAL_SETIAP]):
            db._batalkan_dalam(conn, id_nota, ALASAN_BATAL[urutan % len(ALASAN_BATAL)],
                               kepala, waktu=f'{tanggal_nota} 15:30:00')
        ringkas = conn.execute('''
            SELECT COUNT(*) AS transaksi, MIN(tanggal) AS awal, MAX(tanggal) AS akhir,
                   SUM(jenis='masuk') AS masuk, SUM(jenis='keluar') AS keluar
            FROM nota WHERE kode_nota GLOB ?
        ''', (PREFIX_NOTA+'*',)).fetchone()
        if tuple(ringkas) != (JUMLAH_NOTA, awal.isoformat(), akhir.isoformat(), NOTA_MASUK, JUMLAH_NOTA-NOTA_MASUK):
            raise RuntimeError('Jumlah atau rentang transaksi simulasi tidak sesuai.')
        if conn.execute('PRAGMA foreign_key_check').fetchone() is not None:
            raise RuntimeError('Relasi SQLite tidak konsisten.')
        dibatalkan = conn.execute("SELECT COUNT(*) FROM nota WHERE kode_nota GLOB ? AND status = 'dibatalkan'",
                                  (PREFIX_NOTA+'*',)).fetchone()[0]
        return dict(ringkas) | {'dibatalkan': dibatalkan}


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--tanggal-akhir', type=date.fromisoformat, default=date.today())
    parser.add_argument('--cadangan', type=Path, required=True, help='Jalur file .db baru untuk cadangan')
    parser.add_argument('--apply', action='store_true', help='Konfirmasi tulis ke atk.db di folder skrip')
    args = parser.parse_args()
    if not args.apply:
        parser.error('Pakai --apply untuk mengisi database.')
    hasil = isi_transaksi(args.tanggal_akhir, cadangan=args.cadangan)
    print(json.dumps(hasil, ensure_ascii=False))
