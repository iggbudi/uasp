"""Isi data simulasi multi-periode otomatis bila atk.db belum ada (untuk aplikasi demo live).

Hanya aktif bila variabel lingkungan ATK_DATA_SIMULASI bernilai 1. Di Streamlit Community
Cloud, tulis baris ATK_DATA_SIMULASI = "1" pada Settings > Secrets; secret tingkat atas juga
tersedia sebagai variabel lingkungan. Tanpa saklar ini, database kosong tetap membuka form
Buat Akun Kepala Pertama seperti biasa.

Saklar ini membuat akun demo dengan sandi latihan yang diketahui umum. Nyalakan hanya untuk
aplikasi demo berisi data fiktif, jangan untuk data sungguhan.
"""
from datetime import date
import os

import database as db
import isi_contoh
import keamanan
from seed_owner_kpi import isi_skenario
from seed_transaksi import isi_transaksi

SAKLAR = 'ATK_DATA_SIMULASI'


def diaktifkan():
    return os.environ.get(SAKLAR, '').strip() == '1'


def siapkan_jika_belum_ada(hari=None):
    """Bangun atk.db berisi data simulasi bila berkasnya belum ada.

    Database dibangun di berkas sementara lalu dipindahkan dengan os.replace, sehingga
    aplikasi tidak pernah membuka database yang baru terisi sebagian. Kembalikan
    ringkasan isi, atau None bila atk.db sudah ada (database lama tidak disentuh).
    """
    tujuan = db.DB_PATH
    if tujuan.exists():
        return None
    hari = hari or date.today()
    sementara = tujuan.with_name(f'{tujuan.name}.{os.getpid()}.menyiapkan')
    sementara.unlink(missing_ok=True)
    db.DB_PATH = sementara
    try:
        isi_contoh.isi()
        isi_transaksi(hari)
        isi_skenario(hari)
        with db.koneksi() as conn:
            kepala = conn.execute(
                "SELECT id_pengguna FROM pengguna WHERE nama_pengguna = 'kepala_demo'").fetchone()[0]
        keamanan.buat_akun_terkelola(kepala, 'owner_demo', 'Pemilik Simulasi', 'owner',
                                     isi_contoh.SANDI_LATIHAN)
        with db.koneksi() as conn:
            ringkas = dict(conn.execute('''
                SELECT COUNT(*) AS nota, SUM(status = 'dibatalkan') AS dibatalkan,
                       COUNT(DISTINCT substr(tanggal, 1, 7)) AS bulan,
                       (SELECT COUNT(*) FROM pengguna) AS akun
                FROM nota
            ''').fetchone())
    except BaseException:
        sementara.unlink(missing_ok=True)
        raise
    finally:
        db.DB_PATH = tujuan
    if tujuan.exists():  # Proses lain sudah lebih dulu menyiapkan database.
        sementara.unlink()
        return None
    os.replace(sementara, tujuan)
    return ringkas
