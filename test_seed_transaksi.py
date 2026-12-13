"""Uji seeder dengan SQLite sementara, bukan database kelas."""
from contextlib import closing
from datetime import date
import sqlite3

import pytest

import database as db
from isi_contoh import isi
from seed_transaksi import awal_tiga_bulan, isi_transaksi, PREFIX_NOTA


def test_awal_tiga_bulan_menyesuaikan_akhir_bulan():
    assert awal_tiga_bulan(date(2026, 12, 1)) == date(2026, 9, 1)
    assert awal_tiga_bulan(date(2026, 5, 31)) == date(2026, 2, 28)


def test_seed_menambah_tepat_200_dan_menjaga_data_lama(tmp_path, monkeypatch):
    monkeypatch.setattr(db, 'DB_PATH', tmp_path / 'seed-uji.db')
    isi()
    akun_lama = 2
    barang_lama = db.daftar_barang()
    nota_lama = {r['kode_nota']: r for r in db.daftar_nota()}
    cadangan = tmp_path / 'sebelum-seed.db'
    isi_transaksi(date(2026, 12, 1), cadangan=cadangan)
    with closing(sqlite3.connect(cadangan.as_uri() + '?mode=ro', uri=True)) as conn:
        assert conn.execute('SELECT COUNT(*) FROM nota').fetchone()[0] == len(nota_lama)
    rows = db.daftar_nota()
    data_sim = [r for r in rows if r['kode_nota'].startswith(PREFIX_NOTA)]
    assert len(data_sim) == 200
    assert min(r['tanggal'] for r in data_sim) == '2026-09-01'
    assert max(r['tanggal'] for r in data_sim) == '2026-12-01'
    assert sum(r['jenis'] == 'masuk' for r in data_sim) == 40
    assert sum(r['jenis'] == 'keluar' for r in data_sim) == 160
    assert all(r['jumlah_baris'] >= 2 for r in data_sim)
    assert {r['kode_nota']: r for r in rows if r['kode_nota'] in nota_lama} == nota_lama
    barang = {r['id_barang']: r for r in db.daftar_barang()}
    assert [barang[r['id_barang']] for r in barang_lama] == barang_lama
    assert db.periksa_selisih_stok() == []
    batal = [r for r in data_sim if r['status'] == 'dibatalkan']
    assert len(batal) == 8
    assert len({r['tanggal'][:7] for r in batal}) >= 3  # transaksi batal di beberapa bulan
    assert all(r['jenis'] == 'keluar' and r['pembatal'] == 'Kepala Gudang' and r['alasan_batal']
               and r['dibatalkan_pada'] == f"{r['tanggal']} 15:30:00" for r in batal)
    with db.koneksi() as conn:
        assert conn.execute('SELECT COUNT(*) FROM pengguna').fetchone()[0] == akun_lama
        assert not conn.execute('PRAGMA foreign_key_check').fetchall()
    with pytest.raises(ValueError, match='sudah ada'):
        isi_transaksi(date(2026, 12, 1))
    assert len(db.daftar_nota()) == len(nota_lama) + 200
