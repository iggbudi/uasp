"""Uji akun pengguna, login, dan penyimpanan sandi."""
from pathlib import Path
import tempfile
import unittest
import database as db
import keamanan


class UjiKeamanan(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.asli = db.DB_PATH
        db.DB_PATH = Path(self.tmp.name) / "uji.db"
        db.init_db()
        self.id_sari = keamanan.buat_pengguna(
            "sari", "Sari Wulandari", "kepala", "Kepala2026")

    def tearDown(self):
        db.DB_PATH = self.asli
        self.tmp.cleanup()

    def ambil(self, nama):
        with db.koneksi() as conn:
            return conn.execute(
                "SELECT * FROM pengguna WHERE nama_pengguna = ?",
                (nama,)).fetchone()

    def ditolak(self, nama, sandi):
        with self.assertRaises(ValueError) as cm:
            keamanan.periksa_login(nama, sandi)
        return str(cm.exception)

    def test_sandi_tidak_tersimpan_apa_adanya(self):
        akun = self.ambil("sari")
        self.assertNotIn("Kepala2026", akun["hash_sandi"])
        self.assertNotIn("Kepala2026", akun["garam"])
        self.assertEqual(len(akun["hash_sandi"]), 64)

    def test_sandi_sama_menghasilkan_hash_berbeda(self):
        keamanan.buat_pengguna("budi", "Budi", "petugas", "Kepala2026")
        self.assertNotEqual(self.ambil("sari")["hash_sandi"],
                            self.ambil("budi")["hash_sandi"])

    def test_login_benar_diterima_tanpa_data_sandi(self):
        akun = keamanan.periksa_login("sari", "Kepala2026")
        self.assertEqual(akun["peran"], "kepala")
        self.assertNotIn("hash_sandi", akun)
        self.assertNotIn("garam", akun)

    def test_nama_pengguna_tidak_peka_huruf_besar(self):
        akun = keamanan.periksa_login("  SARI ", "Kepala2026")
        self.assertEqual(akun["id_pengguna"], self.id_sari)

    def test_login_gagal_selalu_pesan_sama(self):
        keamanan.atur_aktif_pengguna(self.id_sari, False)
        pesan = {
            self.ditolak("sari", "Kepala2026"),
            self.ditolak("sari", "salah-sandi"),
            self.ditolak("tidakada", "Kepala2026"),
            self.ditolak("", ""),
        }
        self.assertEqual(pesan, {keamanan.PESAN_GAGAL})

    def test_sandi_peka_huruf_besar(self):
        self.ditolak("sari", "kepala2026")

    def test_sandi_baru_harus_cukup_panjang(self):
        for sandi in ("", "        ", "pendek"):
            with self.assertRaises(ValueError):
                keamanan.buat_pengguna("budi", "Budi", "petugas", sandi)

    def test_nama_kosong_dan_peran_asing_ditolak(self):
        with self.assertRaises(ValueError):
            keamanan.buat_pengguna("   ", "Budi", "petugas", "Petugas2026")
        with self.assertRaises(ValueError):
            keamanan.buat_pengguna("budi", "Budi", "admin", "Petugas2026")

    def test_nama_kembar_beda_huruf_ditolak(self):
        with self.assertRaises(ValueError) as cm:
            keamanan.buat_pengguna("Sari", "Sari Lain", "petugas",
                                   "Petugas2026")
        self.assertIn("sudah dipakai", str(cm.exception))

    def test_nama_berapostrof_tersimpan(self):
        keamanan.buat_pengguna("dewi", "Dewi O'Neil", "petugas",
                               "Petugas2026")
        akun = keamanan.periksa_login("dewi", "Petugas2026")
        self.assertEqual(akun["nama_lengkap"], "Dewi O'Neil")

    def test_ganti_sandi(self):
        with self.assertRaises(ValueError):
            keamanan.ganti_sandi(self.id_sari, "salah-sandi", "Baru-2026")
        keamanan.ganti_sandi(self.id_sari, "Kepala2026", "Baru-2026")
        self.ditolak("sari", "Kepala2026")
        akun = keamanan.periksa_login("sari", "Baru-2026")
        self.assertEqual(akun["id_pengguna"], self.id_sari)


if __name__ == "__main__":
    unittest.main(verbosity=2)
