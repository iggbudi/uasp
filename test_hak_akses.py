"""Uji hak akses dan riwayat dengan SQLite sementara."""
from contextlib import closing
import sqlite3
import tempfile
from pathlib import Path
import unittest
from unittest.mock import patch

import database as db
import keamanan


class HakAkses(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        p = patch.object(db, 'DB_PATH', Path(tmp.name) / 'uji.db')
        p.start()
        self.addCleanup(p.stop)
        db.init_db()
        self.kepala = keamanan.buat_pengguna('kepala', 'Kepala Simulasi',
                                              'kepala', 'Latihan-A1')
        self.petugas = keamanan.buat_pengguna('petugas', 'Petugas Simulasi',
                                               'petugas', 'Latihan-B1')
        kategori = db.tambah_kategori('Kertas', pelaku=self.kepala)
        self.barang = db.tambah_barang('A', 'Kertas', kategori, 'rim',
                                      5000, 1, pelaku=self.kepala)

    def nota(self, kode='NM-1', jumlah=5):
        return db.simpan_nota(kode, 'masuk', '2026-11-01', 'Pemasok A',
                             [(self.barang, jumlah)], pelaku=self.petugas)

    def test_petugas_ditolak_tanpa_mengubah_nota_atau_stok(self):
        nota = self.nota()
        with self.assertRaises(PermissionError):
            db.batalkan_nota(nota, 'Salah input', pelaku=self.petugas)
        self.assertEqual(db.daftar_nota()[0]['status'], 'aktif')
        self.assertEqual(db.daftar_barang()[0]['stok'], 5)

    def test_riwayat_pembuat_dan_pembatal_tetap_ada(self):
        nota = self.nota()
        self.assertIsNone(db.daftar_nota()[0]['dibatalkan_pada'])
        db.batalkan_nota(nota, 'Salah input', pelaku=self.kepala)
        row = db.daftar_nota()[0]
        self.assertEqual(row['status'], 'dibatalkan')
        self.assertEqual(row['pembuat'], 'Petugas Simulasi')
        self.assertEqual(row['pembatal'], 'Kepala Simulasi')
        self.assertRegex(row['dibatalkan_pada'],
                         r'^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}$')
        self.assertEqual(db.daftar_barang()[0]['stok'], 0)
        with self.assertRaises(ValueError):
            db.batalkan_nota(nota, 'Ulang', pelaku=self.kepala)

    def test_akun_nonaktif_ditolak_walau_id_masih_tersimpan(self):
        keamanan.atur_akun_petugas(self.kepala, self.petugas, False)
        with self.assertRaises(PermissionError):
            self.nota()
        self.assertEqual(db.daftar_nota(), [])

    def test_perubahan_master_dan_akun_ditolak_untuk_petugas(self):
        with self.assertRaises(PermissionError):
            db.ubah_harga(self.barang, 2000, pelaku=self.petugas)
        with self.assertRaises(PermissionError):
            keamanan.daftar_akun(self.petugas)
        self.assertEqual(db.daftar_barang()[0]['harga'], 5000)

    def test_akun_pertama_tidak_bisa_dibuat_dua_kali(self):
        with self.assertRaises(PermissionError):
            keamanan.buat_akun_pertama('baru', 'Kepala Lain', 'Latihan-C1')

    def test_migrasi_mempertahankan_nota_lama_tanpa_mengarang_pelaku(self):
        lama = db.DB_PATH.with_name('lama.db')
        with closing(sqlite3.connect(lama)) as conn, conn:
            conn.execute('CREATE TABLE nota (id_nota INTEGER PRIMARY KEY, kode_nota TEXT)')
            conn.execute('INSERT INTO nota VALUES (?, ?)', (7, 'LAMA'))
        with patch.object(db, 'DB_PATH', lama):
            db.init_db()
            db.init_db()  # menjalankan ulang tidak mengubah catatan lama
            with db.koneksi() as conn:
                row = conn.execute('SELECT * FROM nota').fetchone()
                self.assertEqual(row['kode_nota'], 'LAMA')
                self.assertIsNone(row['dibuat_oleh'])
                self.assertIsNone(row['dibatalkan_oleh'])
                self.assertEqual(list(conn.execute('PRAGMA foreign_key_check')), [])


if __name__ == '__main__':
    unittest.main()
