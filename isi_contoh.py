"""Isi database simulasi baru; tidak menimpa akun atau transaksi yang ada."""
import database as db
import keamanan

# Ini hanya sandi latihan untuk aplikasi lokal dengan data fiktif.
SANDI_LATIHAN = 'LatihanATK2026'


def isi():
    db.init_db()
    with db.koneksi() as conn:
        if any(conn.execute(f'SELECT 1 FROM {t} LIMIT 1').fetchone()
               for t in ('pengguna', 'kategori', 'barang', 'nota')):
            raise SystemExit('Gunakan folder dengan database kosong untuk data simulasi.')
    kepala = keamanan.buat_akun_pertama('kepala_demo', 'Kepala Gudang', SANDI_LATIHAN)
    petugas = keamanan.buat_akun_petugas(kepala, 'petugas_demo', 'Petugas Gudang', SANDI_LATIHAN)
    kategori = db.tambah_kategori('ATK', pelaku=kepala)
    kertas = db.tambah_barang('ATK-01', 'Kertas A4', kategori, 'rim', 50000, 3, pelaku=kepala)
    pulpen = db.tambah_barang('ATK-02', 'Pulpen', kategori, 'buah', 5000, 5, pelaku=kepala)
    db.simpan_nota('NM-001', 'masuk', '2026-11-01', 'Pemasok Simulasi',
                  [(kertas, 10), (pulpen, 20)], pelaku=petugas)
    db.simpan_nota('NK-001', 'keluar', '2026-11-05', 'Bagian Akademik',
                  [(kertas, 2), (pulpen, 4)], pelaku=petugas)
    db.simpan_nota('NK-002', 'keluar', '2026-11-15', 'Bagian Umum',
                  [(pulpen, 3)], pelaku=petugas)
    nota = db.simpan_nota('NK-003', 'keluar', '2026-11-30', 'Bagian Akademik',
                         [(kertas, 1)], pelaku=petugas)
    db.batalkan_nota(nota, 'Salah pilih unit penerima', pelaku=kepala)
    print('Data simulasi ATK tersedia. Akun dan stok awal siap dipakai.')


if __name__ == '__main__':
    isi()
