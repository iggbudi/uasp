# 04 Panduan Pengguna: Sistem Persediaan ATK

> **Contoh jawaban UAS.** Dokumen ini menunjukkan contoh isi `docs/04_panduan_pengguna` untuk studi kasus acuan Persediaan ATK. Kelompok menulis alur sesuai menu dan peran di aplikasinya sendiri, dengan tangkapan layar dari URL live atau aplikasi lokal kelompok. Semua data pada gambar adalah data simulasi (fiktif).

## 1 Sebelum mulai

Buka aplikasi lewat URL live kelompok. Untuk aplikasi lokal, jalankan `streamlit run app.py`, lalu buka `http://localhost:8501`. Gunakan akun demo berikut. Sandi ini hanya untuk data simulasi; ganti sandi bila aplikasi dipakai dengan data sungguhan.

| Peran | Nama pengguna | Sandi simulasi | Tugas utama |
| --- | --- | --- | --- |
| Petugas | `petugas_demo` | `LatihanATK2026` | Mencatat barang masuk dan keluar |
| Kepala | `kepala_demo` | `LatihanATK2026` | Mengelola data barang, membatalkan nota yang salah, mengelola akun |
| Owner | `owner_demo` | `LatihanATK2026` | Membaca dasbor dan memutuskan pembelian |

Menu yang tampil berbeda untuk setiap peran:

| Peran | Menu |
| --- | --- |
| Petugas | Beranda, Data Barang, Catat Nota, Riwayat dan Rekap, Dasbor Periode, Ganti Sandi |
| Kepala | Beranda, Data Barang, Catat Nota, Riwayat dan Rekap, Dasbor Periode, Ganti Sandi, Kelola Akun |
| Owner | Dasbor Owner, Ganti Sandi |

## 2 Masuk, ganti sandi, dan keluar

1. Di halaman **Masuk ke Aplikasi ATK**, isi Nama pengguna dan Sandi, lalu klik **Masuk** (Gambar 1).
2. Setelah masuk, sidebar kiri menulis nama dan peran akun, misalnya "Masuk sebagai Petugas Gudang (petugas)".
3. Untuk mengganti sandi, buka menu **Ganti Sandi**, isi sandi lama, sandi baru dua kali (minimal 8 karakter), lalu klik **Simpan Sandi Baru** (Gambar 2).
4. Klik **Keluar** di sidebar setiap selesai bekerja, terutama di komputer bersama.

![Gambar 1](screenshot/panduan/01-login.png)

*Gambar 1. Halaman masuk.*

![Gambar 2](screenshot/panduan/12-ganti-sandi.png)

*Gambar 2. Ganti Sandi (tersedia untuk semua peran).*

## 3 Petugas: mencatat barang masuk dan keluar

### 3.1 Beranda

Beranda menampilkan jumlah jenis barang aktif, jumlah barang yang perlu ditambah, dan tabel **Barang dengan stok rendah**. Laporkan barang di tabel ini kepada Kepala.

![Gambar 3](screenshot/panduan/02-petugas-beranda.png)

*Gambar 3. Beranda Petugas.*

### 3.2 Mencatat nota

1. Buka **Catat Nota**. Pilih **Jenis nota**: `masuk` untuk barang dari pemasok, `keluar` untuk barang yang diserahkan ke unit kerja.
2. Isi **Kode nota** sesuai nomor dokumen serah terima, tanggal, dan **Pemasok** atau **Unit penerima**.
3. Pilih barang, isi jumlah, klik **Tambahkan ke Nota**. Ulangi untuk barang lain; satu barang hanya boleh muncul sekali.
4. Periksa daftar barang di nota. Klik **Simpan Nota** bila sudah benar, atau **Kosongkan Nota** untuk mengulang (Gambar 4).
5. Stok berubah otomatis. Nota yang sudah disimpan tidak bisa diubah Petugas; bila salah, minta Kepala membatalkannya.

![Gambar 4](screenshot/panduan/03-petugas-catat-nota.png)

*Gambar 4. Nota keluar berisi dua barang, siap disimpan.*

### 3.3 Riwayat dan unduh CSV

Buka **Riwayat dan Rekap**. Saring menurut jenis, status, dan rentang tanggal, atau ketik kode nota atau nama pihak di **Cari kode nota atau pihak**. Pilih nota di **Lihat rincian nota** untuk melihat barang, harga saat transaksi, pembuat, dan jejak pembatalan. Klik **Unduh CSV** untuk menyimpan daftar yang sedang tampil (Gambar 5).

![Gambar 5](screenshot/panduan/04-petugas-riwayat.png)

*Gambar 5. Riwayat nota dengan nota batal beserta pembatal, waktu, dan alasannya.*

### 3.4 Dasbor Periode

**Dasbor Periode** merangkum nota keluar aktif per unit penerima untuk rentang tanggal yang dipilih di **Awal periode** dan **Akhir periode**. Nota batal tidak dihitung. Klik **Unduh Rekap CSV** untuk menyimpan rekapnya (Gambar 6).

![Gambar 6](screenshot/panduan/05-petugas-dasbor-periode.png)

*Gambar 6. Dasbor Periode: kartu, grafik, dan tabel per unit penerima.*

## 4 Kepala: memeriksa dan mengoreksi

Kepala memiliki semua menu Petugas, ditambah hak mengubah data barang, membatalkan nota, dan mengelola akun.

### 4.1 Data barang

Buka **Data Barang**, lalu pilih tindakan: **Tambah Kategori**, **Tambah Barang**, atau **Ubah Harga atau Status**. Untuk mengubah harga, pilih barang, isi harga baru, klik **Simpan Harga**. Harga baru hanya berlaku untuk nota berikutnya; nota lama tetap memakai harga saat transaksi. Barang yang tidak dipakai lagi dinonaktifkan dengan tombol **Nonaktifkan**, bukan dihapus (Gambar 7).

![Gambar 7](screenshot/panduan/06-kepala-data-barang.png)

*Gambar 7. Data Barang: ubah harga atau status.*

### 4.2 Membatalkan nota yang salah

1. Buka **Riwayat dan Rekap**, cari nota, lalu pilih di **Lihat rincian nota**.
2. Isi **Alasan pembatalan** dengan jelas, misalnya "Jumlah barang salah input".
3. Centang **Saya yakin ingin membatalkan nota ini**, lalu klik **Batalkan Nota** (Gambar 8).
4. Nota tidak dihapus. Statusnya menjadi dibatalkan, stok dikembalikan, dan riwayat menyimpan siapa yang membatalkan, kapan, dan alasannya. Bila perlu, catat nota pengganti dengan kode baru.

![Gambar 8](screenshot/panduan/07-kepala-batal-nota.png)

*Gambar 8. Pembatalan nota dengan alasan dan konfirmasi.*

### 4.3 Kelola akun

Buka **Kelola Akun**. Tabel atas menampilkan semua akun dan statusnya. Untuk menambah akun, pilih **Peran akun baru** (Petugas atau Owner), isi nama pengguna, nama lengkap, dan **Sandi awal**, lalu klik tombol tambah. Untuk memblokir staf yang tidak bertugas lagi, pilih akunnya di **Pilih akun**, lalu klik **Nonaktifkan akun**. Akun yang dinonaktifkan langsung tidak bisa masuk, tetapi jejak transaksinya tetap tersimpan (Gambar 9).

![Gambar 9](screenshot/panduan/08-kepala-kelola-akun.png)

*Gambar 9. Kelola Akun: daftar akun dan batas akses per peran.*

## 5 Owner: membaca Dasbor Keputusan Bisnis

Owner hanya melihat **Dasbor Owner** dan **Ganti Sandi**. Dasbor bersifat baca-saja: tidak ada tombol untuk mengubah data.

### 5.1 Memilih bulan dan membaca kartu KPI

1. Pilih **Bulan laporan**. Saat dibuka, yang terpilih adalah bulan penuh terakhir. Bulan berjalan dihitung sampai hari ini.
2. Baris **KPI periode terpilih** berisi nilai pemakaian ATK pada bulan itu beserta persentase perubahan dibanding rentang yang sama bulan sebelumnya. Keterangan di bawah kartu menyebut rentang dan nilai pembandingnya.
3. Baris **KPI kondisi saat ini** berisi jenis barang habis, jenis barang di batas minimum, dan estimasi nilai stok. Angka di baris ini tidak berubah ketika bulan diganti (Gambar 10).

![Gambar 10](screenshot/panduan/09-owner-kpi.png)

*Gambar 10. Dasbor Owner: KPI periode terpilih dan KPI kondisi saat ini.*

### 5.2 Daftar prioritas dan tren

**Daftar prioritas pembelian** berisi barang yang habis atau sudah di batas minimum; barang habis ditaruh di atas. Grafik **Tren nilai pemakaian bulanan** menunjukkan nilai pemakaian hingga enam bulan terakhir; arahkan kursor ke batang untuk melihat nilainya (Gambar 11).

![Gambar 11](screenshot/panduan/10-owner-prioritas-tren.png)

*Gambar 11. Daftar prioritas pembelian dan grafik tren.*

### 5.3 Peringkat dan unduh CSV

**Peringkat unit penerima** dan **Peringkat barang** mengurutkan nilai pemakaian dari yang terbesar. Klik **Unduh CSV nota periode** untuk mendapatkan daftar nota keluar aktif yang membentuk kartu nilai pemakaian. Jumlah kolom nilai di CSV sama dengan kartu tersebut (Gambar 12).

![Gambar 12](screenshot/panduan/11-owner-peringkat-csv.png)

*Gambar 12. Peringkat unit dan barang, serta tombol unduh CSV.*

### 5.4 Alur keputusan singkat

1. Lihat kartu **Jenis barang habis** dan **Daftar prioritas pembelian**.
2. Cocokkan dengan **Peringkat barang**: barang yang habis dan banyak dipakai dibeli lebih dulu.
3. Lihat **Peringkat unit penerima** untuk mengetahui unit yang pemakaiannya naik, lalu minta penjelasan unit itu.
4. Setelah barang datang dan dicatat Petugas, buka lagi dasbor: barang tersebut harus hilang dari daftar prioritas. Contoh keputusan dengan angka simulasi ada di docs/02 Bagian 8.

## 6 Pesan yang mungkin muncul

| Pesan | Artinya | Yang dilakukan |
| --- | --- | --- |
| Nama pengguna atau sandi salah. | Nama pengguna atau sandi tidak cocok, atau akun sudah dinonaktifkan Kepala. | Periksa huruf besar-kecil sandi. Bila masih gagal, minta Kepala memeriksa status akun. |
| Sandi lama salah. | Sandi lama yang diketik tidak sesuai. | Ketik ulang sandi yang dipakai saat masuk. |
| Sandi baru dan ulangannya tidak sama. | Isian sandi baru dan ulangannya berbeda. | Ketik ulang keduanya dengan teliti. |
| Stok … tidak cukup: tersedia …, diminta … | Jumlah keluar melebihi stok tercatat, misalnya "Stok Kertas A4 tidak cukup: tersedia 6, diminta 50." | Kurangi jumlah, atau catat dulu nota masuk bila barang sebenarnya sudah datang. |
| Kode nota sudah dipakai. Gunakan kode lain. | Kode nota harus unik. | Pakai nomor dokumen serah terima yang belum dicatat. |
| Centang konfirmasi sebelum membatalkan nota. | Kotak konfirmasi belum dicentang. | Centang kotak, lalu klik Batalkan Nota lagi. |
| Alasan pembatalan wajib diisi. | Pembatalan selalu memerlukan alasan yang tercatat. | Tulis alasan singkat yang bisa diperiksa, misalnya "Jumlah barang salah input". |
| Akun tidak memiliki izin untuk tindakan ini. | Peran akun tidak boleh melakukan tindakan itu. | Minta peran yang berwenang (lihat docs/02 Bagian 2). |
| Sesi berakhir. Silakan masuk kembali. | Akun dinonaktifkan atau diubah saat sedang dipakai. | Masuk kembali; bila ditolak, hubungi Kepala. |
| Ada stok yang tidak cocok dengan riwayat nota aktif. | Stok di tabel barang berbeda dengan hasil hitung dari nota aktif. | Jangan mencatat nota baru dulu; Kepala memeriksa tabel selisih yang tampil di Beranda. |
| Tidak ada data pembanding untuk rentang yang setara di bulan sebelumnya. | Bulan sebelumnya belum punya transaksi pada rentang tanggal yang sama. | Baca nilai bulan ini tanpa persentase; bandingkan dengan grafik tren. |
