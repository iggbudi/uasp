"""Tambah skenario fiktif Dasbor Owner tanpa mengubah nota atau barang lama."""
from argparse import ArgumentParser
from datetime import date, timedelta
import json
from pathlib import Path

import database as db
from seed_transaksi import _cadangkan

PREFIX = 'SIM-KPI-'
KATEGORI = 'Simulasi KPI Owner'
BARANG = (
    ('Tinta Printer Hitam', 'botol', 78_000, 5),
    ('Label Arsip A4', 'pak', 35_000, 4),
    ('Buku Agenda', 'buah', 28_500, 10),
    ('Pita Perekat Bening', 'rol', 12_500, 8),
)


def isi_skenario(hari, *, cadangan=None):
    if not db.DB_PATH.is_file():
        raise FileNotFoundError('Siapkan atk.db dan akun Kepala terlebih dahulu.')
    bulan_ini = hari.replace(day=1)
    bulan_lalu = (bulan_ini - timedelta(days=1)).replace(day=1)
    nota = (
        ('masuk', bulan_lalu, 'Simulasi Pemasok KPI', (24, 18, 40, 30)),
        ('keluar', bulan_lalu, 'Simulasi Akademik', (6, 4, 10, 8)),
        ('keluar', bulan_lalu.replace(day=18), 'Simulasi Umum', (7, 5, 8, 7)),
        ('keluar', bulan_ini, 'Simulasi Akademik', (8, 6, 7, 6)),
        ('keluar', hari, 'Simulasi Keuangan', (3, 3, 5, 4)),
    )
    with db.koneksi() as conn:
        conn.execute('BEGIN IMMEDIATE')
        for tabel, kolom in (('nota', 'kode_nota'), ('barang', 'kode_barang')):
            if conn.execute(f'SELECT 1 FROM {tabel} WHERE {kolom} GLOB ? LIMIT 1', (PREFIX + '*',)).fetchone():
                raise ValueError('Skenario SIM-KPI sudah ada. Database tidak diubah.')
        kepala = conn.execute("SELECT MIN(id_pengguna) FROM pengguna WHERE peran='kepala' AND aktif=1").fetchone()[0]
        petugas = conn.execute("SELECT MIN(id_pengguna) FROM pengguna WHERE peran='petugas' AND aktif=1").fetchone()[0]
        db.wajib_peran(conn, kepala, 'kepala')
        if cadangan is not None:
            _cadangkan(cadangan)
        conn.execute('INSERT INTO kategori (nama_kategori) VALUES (?) '
                     'ON CONFLICT(nama_kategori) DO NOTHING', (KATEGORI,))
        kategori = conn.execute('SELECT id_kategori FROM kategori WHERE nama_kategori=?', (KATEGORI,)).fetchone()[0]
        barang = [conn.execute('''
            INSERT INTO barang (kode_barang, nama_barang, id_kategori, satuan, harga, stok_minimum)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (f'{PREFIX}B{i:02d}', nama, kategori, satuan, harga, minimum)).lastrowid
                  for i, (nama, satuan, harga, minimum) in enumerate(BARANG, 1)]
        for i, (jenis, tanggal, pihak, jumlah) in enumerate(nota, 1):
            pelaku = kepala if jenis == 'masuk' else (petugas or kepala)
            db.wajib_peran(conn, pelaku, 'petugas', 'kepala')
            rincian = list(zip(barang, jumlah, strict=True))
            kode, tanggal_iso, pihak = db.periksa_isi_nota(f'{PREFIX}N{i:02d}', jenis, tanggal, pihak, rincian)
            id_nota = conn.execute('''
                INSERT INTO nota (kode_nota, jenis, tanggal, pihak, dibuat_oleh)
                VALUES (?, ?, ?, ?, ?)
            ''', (kode, jenis, tanggal_iso, pihak, pelaku)).lastrowid
            for item, kuantitas in rincian:
                db._simpan_satu_baris(conn, id_nota, jenis, item, kuantitas)
        if conn.execute('PRAGMA foreign_key_check').fetchone() is not None:
            raise RuntimeError('Relasi database tidak konsisten.')
    return {'nota_baru': len(nota), 'barang_baru': len(BARANG), 'awal': bulan_lalu.isoformat(), 'akhir': hari.isoformat()}


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--tanggal-akhir', type=date.fromisoformat, default=date.today())
    parser.add_argument('--cadangan', type=Path, required=True)
    parser.add_argument('--apply', action='store_true')
    args = parser.parse_args()
    if not args.apply:
        parser.error('Pakai --apply untuk mengisi database aktif.')
    if args.tanggal_akhir > date.today():
        parser.error('Tanggal akhir tidak boleh di masa depan.')
    print(json.dumps(isi_skenario(args.tanggal_akhir, cadangan=args.cadangan), ensure_ascii=False))
