"""Uji periode, satuan, harga historis dan kesamaan CSV."""
import csv
import io
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import database as db
import isi_contoh
import laporan


class LaporanPeriode(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        p = patch.object(db, 'DB_PATH', Path(tmp.name) / 'uji.db')
        p.start()
        self.addCleanup(p.stop)
        isi_contoh.isi()

    def test_satu_nota_dengan_dua_baris_dihitung_sekali(self):
        rows = laporan.rekap_periode('2026-11-05', '2026-11-05')
        self.assertEqual(rows, [{'pihak': 'Bagian Akademik', 'jumlah_nota': 1,
                                 'total_nilai': 120000}])

    def test_nota_batal_dan_barang_masuk_tidak_masuk_laporan(self):
        rows = laporan.rekap_periode('2026-11-01', '2026-11-30')
        self.assertEqual(laporan.indikator(rows), (2, 2, 135000))
        self.assertEqual(laporan.rekap_periode('2026-11-30', '2026-11-30'), [])

    def test_periode_terbalik_ditolak_dan_tanggal_kosong_aman(self):
        with self.assertRaises(ValueError):
            laporan.rekap_periode('2026-12-01', '2026-11-01')
        rows = laporan.rekap_periode('2026-12-01', '2026-12-31')
        self.assertEqual(laporan.indikator(rows), (0, 0, 0))

    def test_csv_memakai_baris_dan_total_yang_sama(self):
        rows = laporan.rekap_periode('2026-11-01', '2026-11-30')
        data = list(csv.DictReader(io.StringIO(laporan.ekspor_rekap(rows))))
        self.assertEqual(data, [{'unit_penerima': r['pihak'],
                                 'jumlah_nota': str(r['jumlah_nota']),
                                 'total_nilai': str(r['total_nilai'])} for r in rows])

    def test_perubahan_harga_master_tidak_mengubah_angka_historis(self):
        kepala = next(a for a in db.daftar_nota() if a['pembatal'])['dibatalkan_oleh']
        db.ubah_harga(db.daftar_barang()[0]['id_barang'], 90000, pelaku=kepala)
        rows = laporan.rekap_periode('2026-11-01', '2026-11-30')
        self.assertEqual(laporan.indikator(rows)[2], 135000)


if __name__ == '__main__':
    unittest.main()
