"""Database ATK: barang, nota, rekap, dan tabel pengguna."""
from contextlib import contextmanager
import csv
from datetime import date
import io
from pathlib import Path
import sqlite3

DB_PATH = Path(__file__).resolve().with_name("atk.db")


@contextmanager
def koneksi():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def _buat_tabel_pengguna(conn, nama):
    # Nama tabel diberikan oleh kode migrasi, bukan input form.
    conn.execute(f"""
        CREATE TABLE {nama} (
            id_pengguna INTEGER PRIMARY KEY,
            nama_pengguna TEXT NOT NULL COLLATE NOCASE UNIQUE,
            nama_lengkap TEXT NOT NULL,
            peran TEXT NOT NULL CHECK (peran IN ('petugas', 'kepala', 'owner')),
            garam TEXT NOT NULL,
            hash_sandi TEXT NOT NULL,
            aktif INTEGER NOT NULL DEFAULT 1 CHECK (aktif IN (0, 1)),
            CHECK (length(trim(nama_pengguna)) > 0),
            CHECK (length(trim(nama_lengkap)) > 0)
        )
    """)


def _siapkan_pengguna(conn):
    skema = conn.execute("SELECT sql FROM sqlite_master WHERE type='table' AND name='pengguna'").fetchone()
    if skema is None:
        _buat_tabel_pengguna(conn, 'pengguna')
        return False
    if "'owner'" in skema['sql'].lower():
        return False

    # SQLite tidak mendukung ALTER CHECK. Salin dengan ID yang sama agar FK nota utuh.
    tambahan = conn.execute("""
        SELECT sql FROM sqlite_master
        WHERE tbl_name='pengguna' AND type IN ('index', 'trigger') AND sql IS NOT NULL
        ORDER BY type, name
    """).fetchall()
    _buat_tabel_pengguna(conn, 'pengguna_migrasi_owner')
    conn.execute("""
        INSERT INTO pengguna_migrasi_owner
            (id_pengguna, nama_pengguna, nama_lengkap, peran, garam, hash_sandi, aktif)
        SELECT id_pengguna, nama_pengguna, nama_lengkap, peran, garam, hash_sandi, aktif
        FROM pengguna
    """)
    conn.execute('DROP TABLE pengguna')
    conn.execute('ALTER TABLE pengguna_migrasi_owner RENAME TO pengguna')
    for objek in tambahan:
        conn.execute(objek['sql'])
    return True


def init_db():
    with koneksi() as conn:
        # Hanya koneksi init: SQLite perlu ini sebelum transaksi untuk migrasi tabel.
        # Koneksi aplikasi lain tetap memakai FK; relasi dicek sebelum commit migrasi.
        conn.execute("PRAGMA foreign_keys = OFF")
        conn.execute("BEGIN IMMEDIATE")
        conn.execute("""
            CREATE TABLE IF NOT EXISTS kategori (
                id_kategori INTEGER PRIMARY KEY,
                nama_kategori TEXT NOT NULL COLLATE NOCASE UNIQUE,
                CHECK (length(trim(nama_kategori)) > 0)
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS barang (
                id_barang INTEGER PRIMARY KEY,
                kode_barang TEXT NOT NULL COLLATE NOCASE UNIQUE,
                nama_barang TEXT NOT NULL,
                id_kategori INTEGER NOT NULL,
                satuan TEXT NOT NULL,
                harga INTEGER NOT NULL DEFAULT 0,
                stok INTEGER NOT NULL DEFAULT 0,
                stok_minimum INTEGER NOT NULL DEFAULT 0,
                aktif INTEGER NOT NULL DEFAULT 1,
                CHECK (length(trim(kode_barang)) > 0),
                CHECK (length(trim(nama_barang)) > 0),
                CHECK (length(trim(satuan)) > 0),
                CHECK (typeof(harga) = 'integer' AND harga >= 0),
                CHECK (typeof(stok) = 'integer' AND stok >= 0),
                CHECK (typeof(stok_minimum) = 'integer'
                       AND stok_minimum >= 0),
                CHECK (aktif IN (0, 1)),
                FOREIGN KEY (id_kategori)
                    REFERENCES kategori(id_kategori)
                    ON DELETE RESTRICT
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS nota (
                id_nota INTEGER PRIMARY KEY,
                kode_nota TEXT NOT NULL COLLATE NOCASE UNIQUE,
                jenis TEXT NOT NULL CHECK (jenis IN ('masuk', 'keluar')),
                tanggal TEXT NOT NULL,
                pihak TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'aktif'
                    CHECK (status IN ('aktif', 'dibatalkan')),
                alasan_batal TEXT NOT NULL DEFAULT '',
                CHECK (length(trim(kode_nota)) > 0),
                CHECK (length(trim(pihak)) > 0)
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS rincian_nota (
                id_rincian INTEGER PRIMARY KEY,
                id_nota INTEGER NOT NULL,
                id_barang INTEGER NOT NULL,
                jumlah INTEGER NOT NULL,
                harga_saat_transaksi INTEGER NOT NULL,
                UNIQUE (id_nota, id_barang),
                CHECK (typeof(jumlah) = 'integer' AND jumlah > 0),
                CHECK (typeof(harga_saat_transaksi) = 'integer'
                       AND harga_saat_transaksi >= 0),
                FOREIGN KEY (id_nota) REFERENCES nota(id_nota)
                    ON DELETE RESTRICT,
                FOREIGN KEY (id_barang) REFERENCES barang(id_barang)
                    ON DELETE RESTRICT
            )
        """)
        migrasi = _siapkan_pengguna(conn)

        # Nota P11 tetap disimpan. Identitas yang belum diketahui = NULL.
        kolom = {r["name"] for r in conn.execute("PRAGMA table_info(nota)")}
        for nama in ("dibuat_oleh", "dibatalkan_oleh"):
            if nama not in kolom:
                conn.execute(f"ALTER TABLE nota ADD COLUMN {nama} INTEGER "
                             "REFERENCES pengguna(id_pengguna) ON DELETE RESTRICT")
        # Waktu pembatalan (YYYY-MM-DD HH:MM:SS). NULL selama nota aktif,
        # juga untuk nota yang dibatalkan sebelum kolom ini ada.
        if "dibatalkan_pada" not in kolom:
            conn.execute("ALTER TABLE nota ADD COLUMN dibatalkan_pada TEXT")
        if migrasi and conn.execute('PRAGMA foreign_key_check').fetchone() is not None:
            raise sqlite3.IntegrityError('Migrasi Owner dibatalkan: relasi SQLite tidak konsisten.')


def pengguna_aktif(conn, pelaku):
    """Ambil peran terbaru dari basis data."""
    return conn.execute("""
        SELECT id_pengguna, nama_pengguna, nama_lengkap, peran
        FROM pengguna WHERE id_pengguna = ? AND aktif = 1
    """, (pelaku,)).fetchone()


def wajib_peran(conn, pelaku, *diizinkan):
    akun = pengguna_aktif(conn, pelaku)
    if akun is None or akun["peran"] not in diizinkan:
        raise PermissionError("Akun tidak memiliki izin untuk tindakan ini.")
    return akun


@contextmanager
def koneksi_tulis(pelaku, *diizinkan):
    with koneksi() as conn:
        conn.execute("BEGIN IMMEDIATE")
        wajib_peran(conn, pelaku, *diizinkan)
        yield conn


def teks_wajib(nilai, label):
    hasil = str(nilai).strip() if nilai is not None else ""
    if not hasil:
        raise ValueError(f"{label} wajib diisi.")
    return hasil


def angka_minimal(nilai, label, batas):
    if type(nilai) is not int or nilai < batas:
        raise ValueError(f"{label} harus bilangan bulat minimal {batas}.")
    return nilai


def daftar_kategori():
    with koneksi() as conn:
        return [dict(r) for r in conn.execute(
            "SELECT * FROM kategori ORDER BY nama_kategori")]


def tambah_kategori(nama, *, pelaku):
    nama = teks_wajib(nama, "Nama kategori")
    with koneksi_tulis(pelaku, "kepala") as conn:
        cur = conn.execute(
            "INSERT INTO kategori (nama_kategori) VALUES (?)", (nama,))
        return cur.lastrowid


def tambah_barang(kode, nama, kategori, satuan, harga, minimum, *, pelaku):
    kode = teks_wajib(kode, "Kode barang").upper()
    nama = teks_wajib(nama, "Nama barang")
    satuan = teks_wajib(satuan, "Satuan")
    angka_minimal(harga, "Harga", 0)
    angka_minimal(minimum, "Stok minimum", 0)
    with koneksi_tulis(pelaku, "kepala") as conn:
        cur = conn.execute("""
            INSERT INTO barang (kode_barang, nama_barang, id_kategori,
                                satuan, harga, stok_minimum)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (kode, nama, kategori, satuan, harga, minimum))
        return cur.lastrowid


def ubah_harga(id_barang, harga, *, pelaku):
    angka_minimal(harga, "Harga", 0)
    with koneksi_tulis(pelaku, "kepala") as conn:
        conn.execute("UPDATE barang SET harga = ? WHERE id_barang = ?",
                     (harga, id_barang))


def atur_aktif(id_barang, aktif, *, pelaku):
    with koneksi_tulis(pelaku, "kepala") as conn:
        conn.execute("UPDATE barang SET aktif = ? WHERE id_barang = ?",
                     (1 if aktif else 0, id_barang))


def hapus_barang(id_barang, *, pelaku):
    with koneksi_tulis(pelaku, "kepala") as conn:
        conn.execute("DELETE FROM barang WHERE id_barang = ?",
                     (id_barang,))


def daftar_barang(hanya_aktif=False):
    sql = """
        SELECT b.*, k.nama_kategori,
            CASE WHEN b.aktif = 0 THEN 'Nonaktif'
                 WHEN b.stok <= b.stok_minimum THEN 'Perlu ditambah'
                 ELSE 'Cukup' END AS status
        FROM barang AS b
        JOIN kategori AS k ON b.id_kategori = k.id_kategori
    """
    if hanya_aktif:
        sql += " WHERE b.aktif = 1"
    sql += " ORDER BY b.kode_barang"
    with koneksi() as conn:
        return [dict(r) for r in conn.execute(sql)]


def periksa_isi_nota(kode, jenis, tanggal, pihak, rincian):
    kode = teks_wajib(kode, "Kode nota").upper()
    pihak = teks_wajib(pihak, "Pemasok atau unit penerima")
    if jenis not in ("masuk", "keluar"):
        raise ValueError("Jenis nota harus masuk atau keluar.")
    try:
        tanggal = date.fromisoformat(str(tanggal)).isoformat()
    except ValueError:
        raise ValueError("Tanggal harus berformat TTTT-BB-HH.") from None
    if not rincian:
        raise ValueError("Nota harus berisi minimal satu barang.")
    id_barang = [baris[0] for baris in rincian]
    if len(id_barang) != len(set(id_barang)):
        raise ValueError("Satu barang hanya boleh muncul sekali per nota.")
    for _, jumlah in rincian:
        angka_minimal(jumlah, "Jumlah", 1)
    return kode, tanggal, pihak


def simpan_nota(kode, jenis, tanggal, pihak, rincian, *, pelaku):
    """Simpan nota beserta rinciannya; rincian = [(id_barang, jumlah)]."""
    kode, tanggal, pihak = periksa_isi_nota(
        kode, jenis, tanggal, pihak, rincian)
    with koneksi_tulis(pelaku, "petugas", "kepala") as conn:
        cur = conn.execute("""
            INSERT INTO nota (kode_nota, jenis, tanggal, pihak, dibuat_oleh)
            VALUES (?, ?, ?, ?, ?)
        """, (kode, jenis, tanggal, pihak, pelaku))
        id_nota = cur.lastrowid
        for id_barang, jumlah in rincian:
            _simpan_satu_baris(conn, id_nota, jenis, id_barang, jumlah)
        return id_nota


def _simpan_satu_baris(conn, id_nota, jenis, id_barang, jumlah):
    barang = conn.execute("SELECT * FROM barang WHERE id_barang = ?",
                          (id_barang,)).fetchone()
    if barang is None:
        raise ValueError("Barang tidak ditemukan.")
    if not barang["aktif"]:
        raise ValueError(f"{barang['nama_barang']} sudah nonaktif.")
    if jenis == "masuk":
        conn.execute(
            "UPDATE barang SET stok = stok + ? WHERE id_barang = ?",
            (jumlah, id_barang))
    else:
        hasil = conn.execute("""
            UPDATE barang SET stok = stok - ?
            WHERE id_barang = ? AND stok >= ?
        """, (jumlah, id_barang, jumlah))
        if hasil.rowcount == 0:
            raise ValueError(
                f"Stok {barang['nama_barang']} tidak cukup: "
                f"tersedia {barang['stok']}, diminta {jumlah}.")
    conn.execute("""
        INSERT INTO rincian_nota
            (id_nota, id_barang, jumlah, harga_saat_transaksi)
        VALUES (?, ?, ?, ?)
    """, (id_nota, id_barang, jumlah, barang["harga"]))


def batalkan_nota(id_nota, alasan, *, pelaku):
    """Batalkan nota aktif dan balikkan dampak stok dalam satu transaksi."""
    alasan = teks_wajib(alasan, "Alasan pembatalan")
    with koneksi_tulis(pelaku, "kepala") as conn:
        _batalkan_dalam(conn, id_nota, alasan, pelaku)


def _batalkan_dalam(conn, id_nota, alasan, pelaku, waktu=None):
    """Isi pembatalan pada koneksi yang izinnya sudah diperiksa.

    waktu=None berarti waktu server saat ini. Seed simulasi memberi waktu
    fiktif agar nota lama tidak tampak dibatalkan hari ini.
    """
    nota = conn.execute("SELECT * FROM nota WHERE id_nota = ?",
                        (id_nota,)).fetchone()
    if nota is None:
        raise ValueError("Nota tidak ditemukan.")
    if nota["status"] == "dibatalkan":
        raise ValueError("Nota sudah dibatalkan.")
    rincian = conn.execute(
        "SELECT id_barang, jumlah FROM rincian_nota WHERE id_nota = ?",
        (id_nota,)).fetchall()
    for baris in rincian:
        if nota["jenis"] == "keluar":
            conn.execute(
                "UPDATE barang SET stok = stok + ? WHERE id_barang = ?",
                (baris["jumlah"], baris["id_barang"]))
        else:
            hasil = conn.execute("""
                UPDATE barang SET stok = stok - ?
                WHERE id_barang = ? AND stok >= ?
            """, (baris["jumlah"], baris["id_barang"], baris["jumlah"]))
            if hasil.rowcount == 0:
                b = conn.execute(
                    "SELECT nama_barang, stok FROM barang "
                    "WHERE id_barang = ?",
                    (baris["id_barang"],)).fetchone()
                raise ValueError(
                    f"Stok {b['nama_barang']} tinggal {b['stok']}, "
                    "tidak cukup untuk membatalkan nota masuk.")
    conn.execute("""
        UPDATE nota SET status = 'dibatalkan', alasan_batal = ?,
            dibatalkan_oleh = ?,
            dibatalkan_pada = COALESCE(?, datetime('now', 'localtime'))
        WHERE id_nota = ?
    """, (alasan, pelaku, waktu, id_nota))


def daftar_nota(jenis=None, status=None, dari=None, sampai=None, cari=""):
    syarat = []
    param = []
    if jenis:
        syarat.append("n.jenis = ?")
        param.append(jenis)
    if status:
        syarat.append("n.status = ?")
        param.append(status)
    if dari:
        syarat.append("n.tanggal >= ?")
        param.append(str(dari))
    if sampai:
        syarat.append("n.tanggal <= ?")
        param.append(str(sampai))
    kata = cari.strip() if cari else ""
    if kata:
        syarat.append("(n.kode_nota LIKE ? OR n.pihak LIKE ?)")
        pola = f"%{kata}%"
        param.extend([pola, pola])
    dimana = "WHERE " + " AND ".join(syarat) if syarat else ""
    sql = f"""
        SELECT n.*, pembuat.nama_lengkap AS pembuat,
            pembatal.nama_lengkap AS pembatal,
            COUNT(r.id_rincian) AS jumlah_baris,
            SUM(r.jumlah * r.harga_saat_transaksi) AS total
        FROM nota AS n
        JOIN rincian_nota AS r ON n.id_nota = r.id_nota
        LEFT JOIN pengguna AS pembuat ON n.dibuat_oleh = pembuat.id_pengguna
        LEFT JOIN pengguna AS pembatal ON n.dibatalkan_oleh = pembatal.id_pengguna
        {dimana}
        GROUP BY n.id_nota
        ORDER BY n.tanggal DESC, n.id_nota DESC
    """
    with koneksi() as conn:
        return [dict(r) for r in conn.execute(sql, param)]


def rincian_nota(id_nota):
    with koneksi() as conn:
        return [dict(r) for r in conn.execute("""
            SELECT b.kode_barang, b.nama_barang, b.satuan, r.jumlah,
                r.harga_saat_transaksi,
                r.jumlah * r.harga_saat_transaksi AS subtotal
            FROM rincian_nota AS r
            JOIN barang AS b ON r.id_barang = b.id_barang
            WHERE r.id_nota = ?
            ORDER BY r.id_rincian
        """, (id_nota,))]


def periksa_selisih_stok():
    """Daftar barang yang stoknya beda dengan hitungan nota aktif."""
    with koneksi() as conn:
        return [dict(r) for r in conn.execute("""
            SELECT b.kode_barang, b.nama_barang,
                b.stok AS stok_tersimpan,
                COALESCE(SUM(CASE
                    WHEN n.status = 'aktif' AND n.jenis = 'masuk'
                        THEN r.jumlah
                    WHEN n.status = 'aktif' AND n.jenis = 'keluar'
                        THEN -r.jumlah
                    ELSE 0 END), 0) AS stok_riwayat
            FROM barang AS b
            LEFT JOIN rincian_nota AS r ON b.id_barang = r.id_barang
            LEFT JOIN nota AS n ON r.id_nota = n.id_nota
            GROUP BY b.id_barang
            HAVING stok_tersimpan <> stok_riwayat
            ORDER BY b.kode_barang
        """)]


def rekap_unit_penerima(dari=None, sampai=None):
    """Rekap nota keluar yang aktif per unit penerima."""
    syarat = ["n.jenis = 'keluar'", "n.status = 'aktif'"]
    param = []
    if dari:
        syarat.append("n.tanggal >= ?")
        param.append(str(dari))
    if sampai:
        syarat.append("n.tanggal <= ?")
        param.append(str(sampai))
    dimana = " AND ".join(syarat)
    sql = f"""
        SELECT n.pihak,
            COUNT(DISTINCT n.id_nota) AS jumlah_nota,
            SUM(r.jumlah) AS total_barang,
            SUM(r.jumlah * r.harga_saat_transaksi) AS total_nilai
        FROM nota AS n
        JOIN rincian_nota AS r ON n.id_nota = r.id_nota
        WHERE {dimana}
        GROUP BY n.pihak
        ORDER BY total_nilai DESC, n.pihak
    """
    with koneksi() as conn:
        return [dict(r) for r in conn.execute(sql, param)]


def ekspor_nota_csv(rows):
    buf = io.StringIO()
    tulis = csv.writer(buf, lineterminator="\n")
    tulis.writerow([
        "kode_nota", "jenis", "tanggal", "pihak",
        "status", "jumlah_baris", "total", "alasan_batal", "pembuat", "pembatal",
        "dibatalkan_pada",
    ])
    for r in rows:
        tulis.writerow([
            r["kode_nota"], r["jenis"], r["tanggal"], r["pihak"],
            r["status"], r["jumlah_baris"], r["total"], r["alasan_batal"],
            r["pembuat"], r["pembatal"], r["dibatalkan_pada"],
        ])
    return buf.getvalue()


def ringkasan():
    with koneksi() as conn:
        r = conn.execute("""
            SELECT COUNT(*) AS jenis,
                COALESCE(SUM(CASE WHEN stok <= stok_minimum
                    THEN 1 ELSE 0 END), 0) AS rendah
            FROM barang WHERE aktif = 1
        """).fetchone()
        return r["jenis"], r["rendah"]


if __name__ == "__main__":
    init_db()
    print(f"Database siap di {DB_PATH}")
