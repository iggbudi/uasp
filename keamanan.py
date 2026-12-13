"""Akun pengguna, login, dan penyimpanan sandi yang aman."""
import hashlib
import hmac
import secrets
import sqlite3
import database as db

PERAN = ("petugas", "kepala", "owner")
PERAN_TERKELOLA = ("petugas", "owner")
PANJANG_MINIMAL = 8
PUTARAN = 200_000
PESAN_GAGAL = "Nama pengguna atau sandi salah."


def hash_sandi(sandi, garam):
    """Ubah sandi menjadi hash PBKDF2. Hasil tidak bisa dibalik."""
    hasil = hashlib.pbkdf2_hmac(
        "sha256", sandi.encode("utf-8"), bytes.fromhex(garam), PUTARAN)
    return hasil.hex()


def cocokkan_sandi(sandi, garam, hash_tersimpan):
    """Hitung ulang hash sandi yang diketik, lalu bandingkan."""
    return hmac.compare_digest(hash_sandi(sandi, garam), hash_tersimpan)


def periksa_sandi_baru(sandi):
    if not sandi or not sandi.strip():
        raise ValueError("Sandi wajib diisi.")
    if len(sandi) < PANJANG_MINIMAL:
        raise ValueError(
            f"Sandi minimal {PANJANG_MINIMAL} karakter.")
    return sandi


def ada_pengguna():
    with db.koneksi() as conn:
        jumlah = conn.execute("SELECT COUNT(*) FROM pengguna").fetchone()[0]
    return jumlah > 0


def _sisipkan_pengguna(conn, nama_pengguna, nama_lengkap, peran, sandi):
    nama_pengguna = db.teks_wajib(nama_pengguna, "Nama pengguna")
    nama_lengkap = db.teks_wajib(nama_lengkap, "Nama lengkap")
    if peran not in PERAN:
        raise ValueError("Peran tidak dikenali.")
    periksa_sandi_baru(sandi)
    garam = secrets.token_hex(16)
    try:
        cur = conn.execute("""
            INSERT INTO pengguna
                (nama_pengguna, nama_lengkap, peran, garam, hash_sandi)
            VALUES (?, ?, ?, ?, ?)
        """, (nama_pengguna, nama_lengkap, peran, garam,
              hash_sandi(sandi, garam)))
        return cur.lastrowid
    except sqlite3.IntegrityError:
        raise ValueError("Nama pengguna sudah dipakai.") from None


def buat_pengguna(nama_pengguna, nama_lengkap, peran, sandi):
    """Helper untuk skrip pengujian lokal, bukan aksi dari halaman aplikasi."""
    with db.koneksi() as conn:
        return _sisipkan_pengguna(conn, nama_pengguna, nama_lengkap, peran, sandi)


def buat_akun_pertama(nama, nama_lengkap, sandi):
    with db.koneksi() as conn:
        conn.execute("BEGIN IMMEDIATE")
        if conn.execute("SELECT 1 FROM pengguna LIMIT 1").fetchone():
            raise PermissionError("Akun pertama sudah ada.")
        return _sisipkan_pengguna(conn, nama, nama_lengkap, "kepala", sandi)


def buat_akun_petugas(pelaku, nama, nama_lengkap, sandi):
    return buat_akun_terkelola(pelaku, nama, nama_lengkap, "petugas", sandi)


def buat_akun_terkelola(pelaku, nama, nama_lengkap, peran, sandi):
    with db.koneksi_tulis(pelaku, "kepala") as conn:
        if peran not in PERAN_TERKELOLA:
            raise ValueError("Kepala hanya dapat menambahkan akun Petugas atau Owner.")
        return _sisipkan_pengguna(conn, nama, nama_lengkap, peran, sandi)


def daftar_akun(pelaku):
    with db.koneksi() as conn:
        db.wajib_peran(conn, pelaku, "kepala")
        return [dict(r) for r in conn.execute("""
            SELECT id_pengguna, nama_pengguna, nama_lengkap, peran, aktif
            FROM pengguna ORDER BY nama_pengguna
        """)]


def _atur_akun(pelaku, target, aktif, peran_target):
    with db.koneksi_tulis(pelaku, "kepala") as conn:
        akun = conn.execute("SELECT peran FROM pengguna WHERE id_pengguna = ?", (target,)).fetchone()
        if akun is None or akun["peran"] not in peran_target:
            raise ValueError("Peran akun tidak dapat diatur di sini.")
        conn.execute("UPDATE pengguna SET aktif = ? WHERE id_pengguna = ?",
                     (int(bool(aktif)), target))


def atur_akun_petugas(pelaku, target, aktif):
    return _atur_akun(pelaku, target, aktif, ("petugas",))


def atur_akun_terkelola(pelaku, target, aktif):
    return _atur_akun(pelaku, target, aktif, PERAN_TERKELOLA)


def periksa_login(nama_pengguna, sandi):
    """Kembalikan data pengguna bila login benar. Sandi tidak ikut."""
    nama_pengguna = (nama_pengguna or "").strip()
    with db.koneksi() as conn:
        akun = conn.execute(
            "SELECT * FROM pengguna WHERE nama_pengguna = ?",
            (nama_pengguna,)).fetchone()
    if akun is None or not akun["aktif"]:
        raise ValueError(PESAN_GAGAL)
    if not cocokkan_sandi(sandi or "", akun["garam"], akun["hash_sandi"]):
        raise ValueError(PESAN_GAGAL)
    return {
        "id_pengguna": akun["id_pengguna"],
        "nama_pengguna": akun["nama_pengguna"],
        "nama_lengkap": akun["nama_lengkap"],
        "peran": akun["peran"],
    }


def ganti_sandi(id_pengguna, sandi_lama, sandi_baru):
    with db.koneksi() as conn:
        conn.execute("BEGIN IMMEDIATE")
        akun = conn.execute(
            "SELECT garam, hash_sandi FROM pengguna WHERE id_pengguna = ? AND aktif = 1",
            (id_pengguna,)).fetchone()
        if akun is None:
            raise ValueError("Akun tidak ditemukan.")
        if not cocokkan_sandi(sandi_lama or "", akun["garam"],
                              akun["hash_sandi"]):
            raise ValueError("Sandi lama salah.")
        periksa_sandi_baru(sandi_baru)
        if sandi_baru == sandi_lama:
            raise ValueError("Sandi baru harus berbeda dari sandi lama.")
        garam = secrets.token_hex(16)
        conn.execute("""
            UPDATE pengguna SET garam = ?, hash_sandi = ?
            WHERE id_pengguna = ?
        """, (garam, hash_sandi(sandi_baru, garam), id_pengguna))


def atur_aktif_pengguna(id_pengguna, aktif):
    """Akun tidak dihapus agar riwayat yang merujuknya tetap terbaca."""
    with db.koneksi() as conn:
        conn.execute(
            "UPDATE pengguna SET aktif = ? WHERE id_pengguna = ?",
            (1 if aktif else 0, id_pengguna))
