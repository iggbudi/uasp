# Sistem Persediaan ATK

> **Contoh jawaban UAS.** README ini menunjukkan contoh isi README repositori untuk studi kasus acuan Persediaan ATK. Bagian bertanda *(isi)* dilengkapi kelompok dengan data sebenarnya. Kelompok menulis README untuk aplikasinya sendiri; jangan menyalin isi kasus ATK.

**URL aplikasi live:** https://uasp26.streamlit.app/  
**Repositori:** https://github.com/iggbudi/uasp  
**Versi PDF:** [contoh-jawaban-uas-persediaan-atk.pdf](contoh-jawaban-uas-persediaan-atk.pdf) (README ini dan docs/01 sampai docs/04 dalam satu berkas)

Aplikasi web untuk mencatat persediaan alat tulis kantor (ATK) di gudang sebuah instansi. Barang masuk dari pemasok dan keluar ke unit kerja dicatat sebagai nota, sehingga stok selalu sesuai riwayat. Masalah bisnis yang diselesaikan:

- Stok dicatat manual sehingga barang sering diketahui habis setelah ada permintaan.
- Koreksi transaksi tidak meninggalkan jejak siapa yang mengubah dan mengapa.
- Pemilik tidak punya ringkasan pemakaian per bulan dan per unit untuk memutuskan pembelian.

Data di aplikasi dan dokumen ini adalah data simulasi (fiktif).

## Anggota kelompok

| Nama | NIM | Peran dalam tim |
| --- | --- | --- |
| *(isi)* | *(isi)* | Ketua; basis data dan hak akses |
| *(isi)* | *(isi)* | Dasbor Owner dan laporan CSV |
| *(isi)* | *(isi)* | Pengujian black-box dan pytest |
| *(isi)* | *(isi)* | Dokumentasi, deployment, dan data simulasi |

## Peran aplikasi dan akun demo

Semua akun demo memakai sandi simulasi `LatihanATK2026`. Akun ini hanya untuk data simulasi.

| Peran | Pola peran UAS | Nama pengguna | Yang bisa dilakukan |
| --- | --- | --- | --- |
| Petugas | Operasional/Pencatat | `petugas_demo` | Mencatat nota barang masuk dan keluar, melihat riwayat dan Dasbor Periode |
| Kepala | Pengawas/Korektor | `kepala_demo` | Semua tugas Petugas, mengubah data barang, membatalkan nota dengan alasan, mengelola akun |
| Owner | Pengambil Keputusan (baca-saja) | `owner_demo` | Membaca Dasbor Owner, mengunduh CSV, menentukan prioritas pembelian |

Pemeriksaan hak akses dilakukan di fungsi backend, bukan hanya dengan menyembunyikan menu. Rincian matriks akses ada di [docs/02_rancangan_akses_dan_dasbor.md](docs/02_rancangan_akses_dan_dasbor.md).

## Dokumen

| Dokumen | Isi |
| --- | --- |
| [docs/01_erd_dan_kamus_data.md](docs/01_erd_dan_kamus_data.md) | ERD terbaru dan kamus data |
| [docs/02_rancangan_akses_dan_dasbor.md](docs/02_rancangan_akses_dan_dasbor.md) | Matriks hak akses, 4 pertanyaan uji dasbor, KPI, dan contoh keputusan |
| [docs/03_hasil_pengujian.md](docs/03_hasil_pengujian.md) | Skenario black-box dan hasil pytest |
| [docs/04_panduan_pengguna.md](docs/04_panduan_pengguna.md) | Alur penggunaan per peran dengan tangkapan layar |

## Struktur folder

```text
app.py                Tampilan Streamlit dan menu per peran
coba_laporan.py       Mencetak angka rekap untuk dicocokkan dengan dasbor
data_awal.py          Mengisi data simulasi otomatis untuk aplikasi live bila atk.db belum ada
database.py           Skema SQLite, transaksi, pembatalan, dan pemeriksaan hak akses
isi_contoh.py         Mengisi akun demo, barang, dan tiga nota contoh ke database kosong
keamanan.py           Hash sandi, login, ganti sandi, kelola akun
laporan.py            Rekap Dasbor Periode untuk Petugas dan Kepala
laporan_owner.py      KPI, tren, peringkat, dan CSV Dasbor Owner
requirements-uji.txt  Paket aplikasi ditambah pytest
requirements.txt      Paket untuk menjalankan aplikasi
seed_owner_kpi.py     Skenario stok habis dan batas minimum untuk KPI Owner
seed_transaksi.py     Data simulasi tiga bulan: 200 nota, termasuk nota batal
test_*.py             Pengujian otomatis pytest (21 tes)
docs/                 Dokumen 01 sampai 04
docs/erd/             Berkas ERD draw.io dan PNG
docs/screenshot/      Tangkapan layar pengujian dan panduan
.gitignore            Mengabaikan .venv, __pycache__, .pytest_cache, .env, dan database lokal
```

## Menjalankan di komputer sendiri

Kebutuhan: Python 3.12 dan Streamlit 1.58.0 (terpasang lewat `requirements.txt`). Perintah di bawah untuk PowerShell di Windows; jalankan dari folder yang memuat `app.py`. Di macOS/Linux, ganti `py -3.12` dengan `python3.12` dan `.venv\Scripts\python.exe` dengan `.venv/bin/python`.

**1. Buat lingkungan dan pasang paket**

```powershell
py -3.12 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements-uji.txt
```

`requirements-uji.txt` memasang isi `requirements.txt` ditambah pytest 9.0.2. Untuk server deployment cukup `requirements.txt`.

**2. Jalankan pengujian otomatis**

```powershell
.venv\Scripts\python.exe -m pytest -q
```

Tes memakai database sementara, sehingga `atk.db` tidak tersentuh.

**3. Mulai dari database kosong**

```powershell
.venv\Scripts\python.exe -m streamlit run app.py
```

Bila `atk.db` belum ada dan saklar data simulasi tidak dinyalakan (lihat bagian Aplikasi live), aplikasi membuat database beserta semua tabel, lalu meminta pembuatan akun Kepala pertama. Untuk mengulang dari kosong, hentikan aplikasi (Ctrl+C) dan hapus `atk.db`.

**4. Isi data simulasi multi-periode**

Hentikan aplikasi bila sedang berjalan. Langkah ini harus dimulai dari database yang tabelnya masih kosong.

```powershell
.venv\Scripts\python.exe isi_contoh.py
.venv\Scripts\python.exe seed_transaksi.py --cadangan cadangan-sebelum-seed.db --apply
.venv\Scripts\python.exe seed_owner_kpi.py --cadangan cadangan-sebelum-kpi.db --apply
.venv\Scripts\python.exe -m streamlit run app.py
```

- `isi_contoh.py` membuat akun `kepala_demo` dan `petugas_demo`, barang, serta tiga nota contoh.
- `seed_transaksi.py` menambah 200 nota selama tiga bulan sampai hari ini, termasuk 8 nota yang dibatalkan Kepala.
- `seed_owner_kpi.py` menambah barang yang habis dan di batas minimum untuk Dasbor Owner.
- Setiap skrip seed menyimpan cadangan database lebih dulu dan menolak dijalankan dua kali.

Akun Owner dibuat lewat aplikasi: masuk sebagai `kepala_demo`, buka **Kelola Akun**, pilih **Peran akun baru** Owner, isi nama pengguna `owner_demo`, nama lengkap, dan sandi awal `LatihanATK2026`, lalu klik **Tambah Owner**.

## Aplikasi live

Aplikasi di-deploy ke Streamlit Community Cloud dari repositori ini dengan berkas utama `app.py`. Pada **Settings > Secrets** ditulis satu baris:

```toml
ATK_DATA_SIMULASI = "1"
```

Saat server berjalan pertama kali dan `atk.db` belum ada, `data_awal.py` mengisi data simulasi tiga bulan terakhir (200 nota, termasuk nota batal) dan skenario KPI Owner, serta membuat ketiga akun demo di atas. Penguji bisa langsung masuk tanpa menyiapkan data. Untuk mencobanya di komputer sendiri, simpan baris yang sama di `.streamlit/secrets.toml` (berkas ini diabaikan Git), hapus `atk.db`, lalu jalankan aplikasi.

- Streamlit Community Cloud tidak menyimpan berkas secara permanen. Setelah aplikasi di-reboot atau tidur, data dibuat ulang dari awal, sehingga transaksi yang dicoba penguji hilang. Ini sesuai untuk aplikasi demo.
- Saklar ini membuat akun dengan sandi simulasi yang tertulis di README. Nyalakan hanya untuk aplikasi berisi data fiktif.

## Sumber dan Alat Bantu

- Kode acuan: modul praktik mata kuliah Pemrograman Bisnis dan Perancangan Sistem Administrasi, Pertemuan 12 sampai 14.
- Dokumentasi resmi: Streamlit (`st.metric`, `st.download_button`, `AppTest`), modul `sqlite3` dan `hashlib` Python, pytest.
- Alat bantu AI: Claude (Anthropic) dipakai untuk menyusun draf dokumen di `docs/`, skrip pengujian browser, dan perbaikan tata letak kartu KPI Owner. Setiap hasil diperiksa dengan menjalankan pytest, skenario black-box, dan pengecekan visual; angka di dokumen diambil dari menjalankan aplikasi, bukan dari jawaban AI.
- *(isi: sumber lain yang dipakai kelompok, beserta bagian yang dibantu)*
