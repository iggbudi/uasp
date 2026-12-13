# 03 Hasil Pengujian: Sistem Persediaan ATK

> **Contoh jawaban UAS.** Dokumen ini menunjukkan contoh isi `docs/03_hasil_pengujian` untuk studi kasus acuan Persediaan ATK. Skenario, akun, dan angka di sini milik kasus ATK; kelompok menyusun skenario dari aturan bisnis dan peran di aplikasinya sendiri. Semua data adalah data simulasi (fiktif).

## 1 Ringkasan pengujian

| Hal | Keterangan |
| --- | --- |
| Tanggal uji | 13 Desember 2026 |
| Lingkungan | Windows 11, Python 3.12.6, Streamlit 1.58.0, Google Chrome dengan layar 1366 × 900 px, aplikasi dijalankan lokal; B23 diuji pada aplikasi live di Streamlit Community Cloud (https://uasp26.streamlit.app/) |
| Data awal | Data contoh (NK-001 sampai NK-003, NK-003 batal), data simulasi 200 nota 13 September 2026 – 13 Desember 2026 (8 nota batal), dan skenario KPI Owner |
| Akun demo | kepala_demo (Kepala), petugas_demo (Petugas), owner_demo (Owner); sandi simulasi LatihanATK2026 |
| Hasil black-box | 23 skenario dijalankan, 23 lulus |
| Hasil pytest | 43 passed in 20.35s (dijalankan di folder instalasi bersih) |
| Temuan | 2 temuan: 2 diperbaiki, 0 masih terbuka (Bagian 4) |

Setiap skenario dijalankan berurutan pada satu database simulasi. Setiap login memakai jendela browser baru, seperti jendela penyamaran. Hasil yang diharapkan ditulis dari aturan bisnis sebelum pengujian. Hasil aktual berisi pesan yang tampil di layar dan nilai yang dibaca langsung dari database.

## 2 Daftar skenario

| ID | Skenario | Peran | Status | Bukti |
| --- | --- | --- | --- | --- |
| B01 | Login dengan sandi benar | Petugas | Lulus | Gambar B01 |
| B02 | Login dengan sandi salah | Kepala | Lulus | Gambar B02 |
| B03 | Ganti sandi sendiri | Petugas | Lulus | Gambar B03 |
| B04 | Keluar, lalu masuk dengan sandi lama dan sandi baru | Petugas | Lulus | Gambar B04 |
| B05 | Akses menu peran Kepala | Kepala | Lulus | Gambar B05 |
| B06 | Akses menu peran Owner | Owner | Lulus | Gambar B06 |
| B07 | Petugas membuka riwayat nota aktif | Petugas | Lulus | Gambar B07 |
| B08 | Penolakan server: petugas membatalkan nota | Petugas | Lulus | log skrip uji |
| B09 | Penolakan server: owner mencatat nota | Owner | Lulus | log skrip uji |
| B10 | Mencatat nota keluar | Petugas | Lulus | Gambar B10 |
| B11 | Mencatat nota keluar melebihi stok | Petugas | Lulus | Gambar B11 |
| B12 | Membatalkan nota tanpa alasan | Kepala | Lulus | Gambar B12 |
| B13 | Membatalkan nota dengan alasan | Kepala | Lulus | Gambar B13 |
| B14 | Kesesuaian kartu KPI, CSV, dan perhitungan manual | Owner | Lulus | Gambar B14 |
| B15 | Ganti filter bulan: KPI periode berubah, KPI saat ini tetap | Owner | Lulus | Gambar B15 |
| B16 | Bulan tanpa data pembanding | Owner | Lulus | Gambar B16 |
| B17 | Filter periode tanpa transaksi | Kepala | Lulus | Gambar B17 |
| B18 | Kepala menonaktifkan akun petugas | Kepala, lalu Petugas | Lulus | Gambar B18 |
| B19 | Data tetap ada setelah aplikasi dijalankan ulang | Kepala | Lulus | Gambar B19 |
| B20 | Memulai dari database kosong | - | Lulus | Gambar B20 |
| B21 | Instalasi bersih di folder baru | - | Lulus | Bagian 5 |
| B22 | Data simulasi otomatis saat database belum ada | Owner | Lulus | Gambar B22 |
| B23 | Pengecekan URL live | Semua | Lulus | Gambar B23 |

Cakupan wajib: login benar dan salah (B01, B02), ganti sandi (B03, B04), akses tiap peran (B05, B06, B07), penolakan di sisi server (B08, B09), pencatatan dan pembatalan dengan alasan (B10 sampai B13), kesesuaian KPI dan CSV (B14), filter periode dan pembanding (B15, B16, B17), instalasi bersih (B21), data simulasi otomatis (B22), dan URL live (B23).

## 3 Rincian skenario

### B01 Login dengan sandi benar

| Bagian | Isi |
| --- | --- |
| Peran | Petugas |
| Kondisi awal | Data simulasi; belum ada yang masuk |
| Langkah | Buka aplikasi, isi nama pengguna dan sandi, klik Masuk |
| Input | petugas_demo / LatihanATK2026 |
| Hasil yang diharapkan | Masuk ke area kerja; sidebar menulis nama dan peran pengguna |
| Hasil aktual | Sidebar: "Masuk sebagai Petugas Gudang (petugas)"; menu: Beranda, Data Barang, Catat Nota, Riwayat dan Rekap, Dasbor Periode, Ganti Sandi |
| Status | **Lulus** |

![Gambar B01](screenshot/uji/B01-login-valid.png)

*Gambar B01. Login dengan sandi benar.*

### B02 Login dengan sandi salah

| Bagian | Isi |
| --- | --- |
| Peran | Kepala |
| Kondisi awal | Belum ada yang masuk |
| Langkah | Isi nama pengguna benar dan sandi salah, klik Masuk |
| Input | kepala_demo / sandi-salah |
| Hasil yang diharapkan | Ditolak dengan pesan umum yang tidak membocorkan bagian mana yang salah; tetap di halaman login |
| Hasil aktual | Pesan: "Nama pengguna atau sandi salah."; menu sidebar tampil: tidak |
| Status | **Lulus** |

![Gambar B02](screenshot/uji/B02-sandi-salah.png)

*Gambar B02. Login dengan sandi salah.*

### B03 Ganti sandi sendiri

| Bagian | Isi |
| --- | --- |
| Peran | Petugas |
| Kondisi awal | Sudah masuk sebagai petugas_demo |
| Langkah | Menu Ganti Sandi, isi sandi lama, sandi baru dua kali, klik Simpan Sandi Baru |
| Input | Lama LatihanATK2026, baru PetugasBaru2026 |
| Hasil yang diharapkan | Pesan sandi berhasil diganti; yang tersimpan di database adalah hash, bukan teks sandi |
| Hasil aktual | Pesan: "Sandi berhasil diganti."; kolom hash_sandi berisi 64 karakter heksadesimal, teks sandi tidak ditemukan di database |
| Status | **Lulus** |

![Gambar B03](screenshot/uji/B03-ganti-sandi.png)

*Gambar B03. Ganti sandi sendiri.*

### B04 Keluar, lalu masuk dengan sandi lama dan sandi baru

| Bagian | Isi |
| --- | --- |
| Peran | Petugas |
| Kondisi awal | Sandi sudah diganti (B03) |
| Langkah | Klik Keluar; masuk dengan sandi lama; masuk lagi dengan sandi baru |
| Input | LatihanATK2026, lalu PetugasBaru2026 |
| Hasil yang diharapkan | Keluar kembali ke halaman login; sandi lama ditolak; sandi baru diterima |
| Hasil aktual | Halaman login tampil: ya; sandi lama: "Nama pengguna atau sandi salah."; sandi baru: masuk |
| Status | **Lulus** |

![Gambar B04](screenshot/uji/B04-masuk-sandi-baru.png)

*Gambar B04. Keluar, lalu masuk dengan sandi lama dan sandi baru.*

### B05 Akses menu peran Kepala

| Bagian | Isi |
| --- | --- |
| Peran | Kepala |
| Kondisi awal | Data simulasi |
| Langkah | Masuk sebagai kepala, lihat menu, buka Kelola Akun |
| Input | kepala_demo / LatihanATK2026 |
| Hasil yang diharapkan | Menu operasional lengkap ditambah Kelola Akun; daftar akun dan batas akses per peran tampil |
| Hasil aktual | Menu: Beranda, Data Barang, Catat Nota, Riwayat dan Rekap, Dasbor Periode, Ganti Sandi, Kelola Akun |
| Status | **Lulus** |

![Gambar B05](screenshot/uji/B05-kelola-akun.png)

*Gambar B05. Akses menu peran Kepala.*

### B06 Akses menu peran Owner

| Bagian | Isi |
| --- | --- |
| Peran | Owner |
| Kondisi awal | Data simulasi |
| Langkah | Masuk sebagai owner_demo, lihat menu |
| Input | owner_demo / LatihanATK2026 |
| Hasil yang diharapkan | Hanya Dasbor Owner dan Ganti Sandi; tidak ada menu pencatatan, data barang, atau kelola akun |
| Hasil aktual | Menu: Dasbor Owner, Ganti Sandi |
| Status | **Lulus** |

![Gambar B06](screenshot/uji/B06-owner-dasbor.png)

*Gambar B06. Akses menu peran Owner.*

### B07 Petugas membuka riwayat nota aktif

| Bagian | Isi |
| --- | --- |
| Peran | Petugas |
| Kondisi awal | Nota NK-002 berstatus aktif |
| Langkah | Menu Riwayat dan Rekap, cari NK-002 |
| Input | NK-002 |
| Hasil yang diharapkan | Riwayat dan rincian tampil; tombol Batalkan Nota tidak ada; ada keterangan hanya kepala yang boleh membatalkan |
| Hasil aktual | Keterangan: "Hanya kepala yang boleh membatalkan nota."; jumlah tombol Batalkan Nota: 0 |
| Status | **Lulus** |

![Gambar B07](screenshot/uji/B07-riwayat-petugas.png)

*Gambar B07. Petugas membuka riwayat nota aktif.*

### B08 Penolakan server: petugas membatalkan nota

| Bagian | Isi |
| --- | --- |
| Peran | Petugas |
| Kondisi awal | NK-002 aktif; tombol batal tidak tampil untuk petugas (B07) |
| Langkah | Panggil database.batalkan_nota sebagai petugas_demo |
| Input | NK-002, alasan "Salah input" |
| Hasil yang diharapkan | Ditolak dengan PermissionError; status NK-002 dan stok Kertas A4 tetap |
| Hasil aktual | PermissionError: Akun tidak memiliki izin untuk tindakan ini.; status aktif; stok Kertas A4 8 rim (sebelumnya 8) |
| Status | **Lulus** |
| Bukti | log skrip uji |

Tombol untuk tindakan ini tidak tampil bagi peran tersebut, jadi pengujiannya memanggil fungsi backend secara langsung, seperti yang bisa dilakukan seseorang yang melewati tampilan. Penolakan terjadi di fungsi, bukan karena tombol disembunyikan.

### B09 Penolakan server: owner mencatat nota

| Bagian | Isi |
| --- | --- |
| Peran | Owner |
| Kondisi awal | Owner tidak punya menu Catat Nota (B06) |
| Langkah | Panggil database.simpan_nota sebagai owner_demo |
| Input | NK-OWNER, Kertas A4 × 1 |
| Hasil yang diharapkan | Ditolak dengan PermissionError; jumlah nota dan total stok tetap |
| Hasil aktual | PermissionError: Akun tidak memiliki izin untuk tindakan ini.; jumlah nota 210 (sebelumnya 210); total stok 2342 (sebelumnya 2342) |
| Status | **Lulus** |
| Bukti | log skrip uji |

Tombol untuk tindakan ini tidak tampil bagi peran tersebut, jadi pengujiannya memanggil fungsi backend secara langsung, seperti yang bisa dilakukan seseorang yang melewati tampilan. Penolakan terjadi di fungsi, bukan karena tombol disembunyikan.

### B10 Mencatat nota keluar

| Bagian | Isi |
| --- | --- |
| Peran | Petugas |
| Kondisi awal | Stok Kertas A4 = 8 rim |
| Langkah | Catat Nota, jenis keluar, isi kode dan unit, tambah 2 rim Kertas A4, klik Simpan Nota |
| Input | NK-UJI-01, Bagian Umum, Kertas A4 × 2 |
| Hasil yang diharapkan | Nota tersimpan berstatus aktif; stok Kertas A4 menjadi 6 rim |
| Hasil aktual | Pesan: "Nota berhasil disimpan."; status nota: aktif; stok Kertas A4: 6 rim |
| Status | **Lulus** |

![Gambar B10](screenshot/uji/B10-catat-nota.png)

*Gambar B10. Mencatat nota keluar.*

### B11 Mencatat nota keluar melebihi stok

| Bagian | Isi |
| --- | --- |
| Peran | Petugas |
| Kondisi awal | Stok Kertas A4 = 6 rim |
| Langkah | Catat Nota, jenis keluar, tambah 50 rim Kertas A4, klik Simpan Nota |
| Input | NK-UJI-02, Kertas A4 × 50 |
| Hasil yang diharapkan | Ditolak dengan pesan stok tidak cukup; nota tidak tersimpan; stok tetap |
| Hasil aktual | Pesan: "Stok Kertas A4 tidak cukup: tersedia 6, diminta 50."; jumlah nota tetap 210; stok Kertas A4 tetap 6 rim |
| Status | **Lulus** |

![Gambar B11](screenshot/uji/B11-stok-tidak-cukup.png)

*Gambar B11. Mencatat nota keluar melebihi stok.*

### B12 Membatalkan nota tanpa alasan

| Bagian | Isi |
| --- | --- |
| Peran | Kepala |
| Kondisi awal | NK-UJI-01 aktif |
| Langkah | Riwayat, cari NK-UJI-01, centang konfirmasi, kosongkan alasan, klik Batalkan Nota |
| Input | Alasan kosong |
| Hasil yang diharapkan | Ditolak dengan pesan alasan wajib diisi; status nota tetap aktif |
| Hasil aktual | Pesan: "Alasan pembatalan wajib diisi."; status nota: aktif |
| Status | **Lulus** |

![Gambar B12](screenshot/uji/B12-batal-tanpa-alasan.png)

*Gambar B12. Membatalkan nota tanpa alasan.*

### B13 Membatalkan nota dengan alasan

| Bagian | Isi |
| --- | --- |
| Peran | Kepala |
| Kondisi awal | NK-UJI-01 aktif; stok Kertas A4 = 6 rim |
| Langkah | Isi alasan, centang konfirmasi, klik Batalkan Nota, lalu lihat rincian nota |
| Input | Unit penerima salah tulis |
| Hasil yang diharapkan | Nota berstatus dibatalkan tanpa dihapus; stok kembali 8 rim; riwayat menampilkan pembatal, waktu, dan alasan; rincian menulis status baru dan label pilihan nota tidak menyebut status lama |
| Hasil aktual | Pesan: "Nota NK-UJI-01 berhasil dibatalkan."; status dibatalkan; alasan "Unit penerima salah tulis"; pembatal Kepala Gudang; waktu 2026-12-13 21:30:33; stok Kertas A4 8 rim; label pilihan "NK-UJI-01 · keluar · 2026-12-13"; rincian: "Status: dibatalkan" |
| Status | **Lulus** |

![Gambar B13](screenshot/uji/B13-batal-dengan-alasan.png)

*Gambar B13. Membatalkan nota dengan alasan.*

### B14 Kesesuaian kartu KPI, CSV, dan perhitungan manual

| Bagian | Isi |
| --- | --- |
| Peran | Owner |
| Kondisi awal | Bulan terpilih November 2026 (bawaan); 4 nota keluar batal di bulan itu |
| Langkah | Baca kartu Nilai pemakaian ATK, klik Unduh CSV nota periode, jumlahkan kolom nilai; bandingkan dengan kueri SQL manual |
| Input | pemakaian_atk_2026-11.csv |
| Hasil yang diharapkan | Kartu = total CSV = hasil kueri manual Rp19.767.000; baris CSV = 53 nota aktif; nota batal tidak ikut |
| Hasil aktual | Kartu Rp19.767.000; total CSV Rp19.767.000 dari 53 baris; keterangan: "CSV berisi 53 nota keluar aktif pada periode terpilih. Jumlah kolom nilai sama dengan kartu Nilai pemakaian ATK; nota batal tidak ikut." |
| Status | **Lulus** |

![Gambar B14](screenshot/uji/B14-unduh-csv.png)

*Gambar B14. Kesesuaian kartu KPI, CSV, dan perhitungan manual.*

### B15 Ganti filter bulan: KPI periode berubah, KPI saat ini tetap

| Bagian | Isi |
| --- | --- |
| Peran | Owner |
| Kondisi awal | Bulan November terpilih |
| Langkah | Ganti Bulan laporan ke Oktober 2026, bandingkan keempat kartu dengan B14 |
| Input | Oktober 2026 |
| Hasil yang diharapkan | Nilai pemakaian berubah; jenis barang habis, di batas minimum, dan estimasi nilai stok tidak berubah; semua angka kartu terbaca utuh |
| Hasil aktual | Pemakaian Rp19.767.000 → Rp18.596.000; Jenis barang habis: 2 → 2; Jenis barang di batas minimum: 2 → 2; Estimasi nilai stok saat ini: Rp57.348.000 → Rp57.348.000; kartu terpotong: 0 |
| Status | **Lulus** |

![Gambar B15](screenshot/uji/B15-filter-oktober.png)

*Gambar B15. Ganti filter bulan: KPI periode berubah, KPI saat ini tetap.*

### B16 Bulan tanpa data pembanding

| Bagian | Isi |
| --- | --- |
| Peran | Owner |
| Kondisi awal | Tidak ada nota pada Agustus 2026 |
| Langkah | Pilih Bulan laporan September 2026 |
| Input | September 2026 |
| Hasil yang diharapkan | Keterangan tidak ada data pembanding; persentase perubahan tidak ditampilkan |
| Hasil aktual | Keterangan pembanding tampil: ya; jumlah tanda persentase pada kartu: 0 |
| Status | **Lulus** |

![Gambar B16](screenshot/uji/B16-tanpa-pembanding.png)

*Gambar B16. Bulan tanpa data pembanding.*

### B17 Filter periode tanpa transaksi

| Bagian | Isi |
| --- | --- |
| Peran | Kepala |
| Kondisi awal | Tidak ada nota pada Agustus 2026 |
| Langkah | Dasbor Periode, isi awal 1 Agustus dan akhir 31 Agustus 2026 |
| Input | 2026/08/01 – 2026/08/31 |
| Hasil yang diharapkan | Kartu bernilai 0 dan ada keterangan tidak ada nota; tidak ada galat atau persentase karangan |
| Hasil aktual | Kartu: {'Nota keluar aktif': '0', 'Unit penerima': '0', 'Nilai pemakaian': 'Rp0'}; keterangan: "Tidak ada nota keluar aktif pada periode ini." |
| Status | **Lulus** |

![Gambar B17](screenshot/uji/B17-periode-kosong.png)

*Gambar B17. Filter periode tanpa transaksi.*

### B18 Kepala menonaktifkan akun petugas

| Bagian | Isi |
| --- | --- |
| Peran | Kepala, lalu Petugas |
| Kondisi awal | petugas_demo aktif |
| Langkah | Kelola Akun, pilih petugas_demo, klik Nonaktifkan akun; lalu coba masuk sebagai petugas_demo |
| Input | petugas_demo / PetugasBaru2026 |
| Hasil yang diharapkan | Akun tercatat tidak aktif; login petugas ditolak |
| Hasil aktual | Kolom aktif = 0; login: "Nama pengguna atau sandi salah." |
| Status | **Lulus** |

![Gambar B18](screenshot/uji/B18-akun-nonaktif.png)

*Gambar B18. Kepala menonaktifkan akun petugas.*

### B19 Data tetap ada setelah aplikasi dijalankan ulang

| Bagian | Isi |
| --- | --- |
| Peran | Kepala |
| Kondisi awal | NK-UJI-01 dicatat (B10) dan dibatalkan (B13), lalu server Streamlit dihentikan dan dijalankan lagi |
| Langkah | Hentikan Streamlit, jalankan lagi, masuk, cari NK-UJI-01 di Riwayat |
| Input | NK-UJI-01 |
| Hasil yang diharapkan | Nota masih ada dengan status dibatalkan dan jejak pembatalannya |
| Hasil aktual | Rincian menampilkan: Dibuat oleh: Petugas Gudang; Dibatalkan oleh: Kepala Gudang; Waktu batal: 2026-12-13 21:30:33; Nota dibatalkan: Unit penerima salah tulis |
| Status | **Lulus** |

![Gambar B19](screenshot/uji/B19-persistensi.png)

*Gambar B19. Data tetap ada setelah aplikasi dijalankan ulang.*

### B20 Memulai dari database kosong

| Bagian | Isi |
| --- | --- |
| Peran | - |
| Kondisi awal | Folder berisi kode saja, tanpa atk.db |
| Langkah | Jalankan streamlit run app.py, buka alamat lokal |
| Input | - |
| Hasil yang diharapkan | Database dan tabel dibuat otomatis; aplikasi meminta pembuatan akun kepala pertama tanpa galat |
| Hasil aktual | atk.db dibuat: ya; jumlah akun: 0; pesan: "Belum ada akun pengguna. Buat akun kepala terlebih dahulu." |
| Status | **Lulus** |

![Gambar B20](screenshot/uji/B20-database-kosong.png)

*Gambar B20. Memulai dari database kosong.*

### B21 Instalasi bersih di folder baru

| Bagian | Isi |
| --- | --- |
| Peran | - |
| Kondisi awal | Folder baru berisi hasil ekstrak paket kode saja; tanpa `.venv`, `__pycache__`, dan `atk.db` |
| Langkah | Buat .venv, pasang requirements-uji.txt, jalankan pytest, isi data contoh, jalankan Streamlit |
| Input | Perintah pada Bagian 5 |
| Hasil yang diharapkan | Semua perintah selesai tanpa galat; pytest lulus; aplikasi menyala |
| Hasil aktual | Python 3.12.6, Streamlit 1.58.0; pytest: 43 passed in 20.35s; /_stcore/health = ok; GET / = HTTP 200 |
| Status | **Lulus** |
| Bukti | Bagian 5 |

### B22 Data simulasi otomatis saat database belum ada

| Bagian | Isi |
| --- | --- |
| Peran | Owner |
| Kondisi awal | Folder berisi kode saja, tanpa atk.db; `.streamlit/secrets.toml` berisi `ATK_DATA_SIMULASI = "1"` seperti Secrets di Streamlit Community Cloud |
| Langkah | Jalankan streamlit run app.py, buka alamat lokal, masuk sebagai owner_demo |
| Input | owner_demo / sandi simulasi |
| Hasil yang diharapkan | Aplikasi langsung menampilkan halaman login (bukan form akun pertama); data beberapa bulan dan tiga akun demo tersedia |
| Hasil aktual | Halaman login tampil; Dasbor Owner menampilkan Rp19.767.000, 2, 2, Rp57.348.000; atk.db berisi 209 nota (9 batal) dalam 4 bulan dan 3 akun |
| Status | **Lulus** |

![Gambar B22](screenshot/uji/B22-data-simulasi-otomatis.png)

*Gambar B22. Data simulasi otomatis saat database belum ada.*

### B23 Pengecekan URL live

| Bagian | Isi |
| --- | --- |
| Peran | Semua |
| Kondisi awal | Aplikasi sudah di-deploy dan database belum ada di server |
| Langkah | Buka URL live di jendela penyamaran, masuk dengan tiap akun demo, buka dasbor dan unduh CSV |
| Input | https://uasp26.streamlit.app/; akun owner_demo, petugas_demo, kepala_demo |
| Hasil yang diharapkan | Halaman terbuka tanpa traceback; data simulasi multi-periode langsung tersedia |
| Hasil aktual | Diuji 13 Desember 2026 di Streamlit Community Cloud. Halaman login langsung tampil tanpa traceback dan tanpa form akun Kepala pertama. Owner: Dasbor Owner menampilkan Rp19.767.000 (naik 6,3% dari Oktober), 2, 2, Rp57.348.000, sama dengan B06; pilihan bulan berisi September sampai Desember 2026; CSV November berisi 53 nota dengan jumlah nilai Rp19.767.000. Petugas: menu tanpa Kelola Akun, riwayat berisi nota sampai 13/12/2026. Kepala: Kelola Akun menampilkan tiga akun demo yang aktif |
| Status | **Lulus** |

![Gambar B23](screenshot/uji/B23-url-live.png)

*Gambar B23. Pengecekan URL live.*

Pengujian ini dilakukan pada URL live di jendela browser terpisah, satu akun setiap kali masuk. Hanya halaman yang dibuka; tidak ada nota atau akun baru yang dibuat, sehingga data live tetap sama dengan data simulasi awal. Bagian atas Gambar B23 adalah Dasbor Owner, kiri bawah Riwayat dan Rekap milik Petugas, kanan bawah Kelola Akun milik Kepala. Data di Streamlit Community Cloud dibuat ulang setiap kali server dinyalakan ulang.

## 4 Temuan dan uji ulang

| ID | Skenario | Tingkat | Gejala | Tindakan | Status |
| --- | --- | --- | --- | --- | --- |
| T01 | B15 | Sedang | Pada layar 1366 × 900 px, empat kartu KPI Owner berada dalam satu baris sehingga angka rupiah terpotong ("Rp19.767.…"). Owner tidak bisa membaca nilai pemakaian dan nilai stok secara utuh. | Kartu dipecah menjadi dua baris berjudul "KPI periode terpilih" dan "KPI kondisi saat ini". Keterangan pembanding dipindah ke bawah kartu pemakaian. | Diperbaiki; uji ulang B15 lulus (tidak ada kartu terpotong) |
| T02 | B13 | Rendah | Setelah nota dibatalkan, kotak "Lihat rincian nota" masih menulis "NK-UJI-01 (aktif)", padahal tabel riwayat dan database sudah berstatus dibatalkan. Label baru benar setelah halaman dibuka ulang. | Label pilihan diganti menjadi kode, jenis, dan tanggal nota (tidak berubah saat dibatalkan); status ditulis terpisah di rincian sebagai "Status: …". | Diperbaiki; uji ulang B13 lulus (label tanpa status lama, rincian menulis Status: dibatalkan) |

![Gambar T01](screenshot/uji/T01-kartu-terpotong-sebelum.png)

*Gambar T01. Kartu KPI Owner sebelum diperbaiki; bandingkan dengan Gambar B15.*

![Gambar T02](screenshot/uji/T02-label-tertinggal-sebelum.png)

*Gambar T02. Label pilihan nota masih "(aktif)" sebelum diperbaiki; bandingkan dengan Gambar B13.*

## 5 Instalasi bersih dan uji otomatis pytest

Paket kode diekstrak ke folder baru. Isi paket diperiksa lebih dulu: 21 berkas, tanpa `.venv`, `__pycache__`, atau berkas `.db`. Perintah berikut dijalankan di folder itu:

| No | Perintah | Hasil |
| --- | --- | --- |
| 1 | `python --version` | Python 3.12.6 |
| 2 | `python -m venv .venv` | Selesai tanpa galat |
| 3 | `.venv\Scripts\python -m pip install -r requirements-uji.txt` | Selesai tanpa galat |
| 4 | `.venv\Scripts\python -m pytest -v` | 43 passed in 20.35s |
| 5 | `.venv\Scripts\python isi_contoh.py` | Data simulasi ATK tersedia. Akun dan stok awal siap dipakai. |
| 6 | `.venv\Scripts\python -m streamlit run app.py` | /_stcore/health = ok; GET / = HTTP 200 |

Ringkasan berkas tes:

| Berkas tes | Yang diverifikasi | Jumlah tes | Hasil |
| --- | --- | --- | --- |
| `test_hak_akses.py` | Otorisasi sisi server: petugas ditolak membatalkan nota dan mengubah data master, akun nonaktif ditolak, jejak pembuat dan pembatal tersimpan | 6 | Lulus |
| `test_owner.py` | Owner baca-saja, KPI pemakaian, pembanding bulan berjalan, stok habis dan batas minimum, kecocokan CSV dengan KPI | 6 | Lulus |
| `test_laporan.py` | Ketepatan rekap periode: nota dua baris dihitung sekali, nota batal tidak dihitung, CSV sama dengan rekap | 5 | Lulus |
| `test_keamanan.py` | Hash sandi, login benar dan salah, ganti sandi | 11 | Lulus |
| `test_alur_ui.py` | Alur antarmuka dengan AppTest: login salah, menu per peran, dasbor, persistensi nota | 8 | Lulus |
| `test_seed_transaksi.py` | Data simulasi tiga bulan: 200 nota, 8 nota batal, data lama tidak berubah | 2 | Lulus |
| `test_seed_owner_kpi.py` | Skenario KPI Owner: stok habis dan batas minimum terisi | 1 | Lulus |
| `test_data_awal.py` | Data simulasi otomatis: saklar ATK_DATA_SIMULASI, database baru berisi data beberapa bulan dan tiga akun, database lama tidak disentuh, aplikasi langsung membuka login | 4 | Lulus |

Tes yang memverifikasi otorisasi sisi server dan ketepatan KPI:

- `test_hak_akses.py::test_akun_nonaktif_ditolak_walau_id_masih_tersimpan`
- `test_hak_akses.py::test_akun_pertama_tidak_bisa_dibuat_dua_kali`
- `test_hak_akses.py::test_migrasi_mempertahankan_nota_lama_tanpa_mengarang_pelaku`
- `test_hak_akses.py::test_perubahan_master_dan_akun_ditolak_untuk_petugas`
- `test_hak_akses.py::test_petugas_ditolak_tanpa_mengubah_nota_atau_stok`
- `test_hak_akses.py::test_riwayat_pembuat_dan_pembatal_tetap_ada`
- `test_laporan.py::test_csv_memakai_baris_dan_total_yang_sama`
- `test_laporan.py::test_nota_batal_dan_barang_masuk_tidak_masuk_laporan`
- `test_laporan.py::test_periode_terbalik_ditolak_dan_tanggal_kosong_aman`
- `test_laporan.py::test_perubahan_harga_master_tidak_mengubah_angka_historis`
- `test_laporan.py::test_satu_nota_dengan_dua_baris_dihitung_sekali`
- `test_owner.py::test_kepala_membuat_owner_tanpa_membuka_akses_tulis`
- `test_owner.py::test_migrasi_peran_preservasi_login_dan_fk`
- `test_owner.py::test_kpi_pemakaian_historis_hanya_untuk_owner_aktif`
- `test_owner.py::test_bulan_berjalan_dibandingkan_dengan_hari_yang_sepadan`
- `test_owner.py::test_stok_habis_dan_batas_minimum_dihitung_terpisah`
- `test_owner.py::test_csv_owner_sama_dengan_kpi_dan_tanpa_nota_batal`

Potongan akhir keluaran `pytest -v`:

```text
test_owner.py::test_stok_habis_dan_batas_minimum_dihitung_terpisah PASSED [ 90%]
test_owner.py::test_csv_owner_sama_dengan_kpi_dan_tanpa_nota_batal PASSED [ 93%]
test_seed_owner_kpi.py::test_seed_owner_mengisi_semua_kpi_tanpa_mengubah_data_lama PASSED [ 95%]
test_seed_transaksi.py::test_awal_tiga_bulan_menyesuaikan_akhir_bulan PASSED [ 97%]
test_seed_transaksi.py::test_seed_menambah_tepat_200_dan_menjaga_data_lama PASSED [100%]
============================= 43 passed in 20.35s =============================
```
