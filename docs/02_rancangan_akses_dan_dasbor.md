# 02 Rancangan Akses dan Dasbor: Sistem Persediaan ATK

> **Contoh jawaban UAS.** Dokumen ini menunjukkan contoh isi `docs/02_rancangan_akses_dan_dasbor` untuk studi kasus acuan Persediaan ATK. Peran, KPI, dan keputusan di sini milik kasus ATK. Kelompok merancang sendiri peran dan KPI dari kebutuhan bisnis kasusnya. Semua angka berasal dari data simulasi (fiktif).

## 1 Tiga peran pengguna

| Pola peran UAS | Peran di aplikasi | Tanggung jawab bisnis | Akun demo |
| --- | --- | --- | --- |
| Operasional/Pencatat | Petugas (`petugas`) | Mencatat barang masuk dari pemasok dan barang keluar ke unit kerja sesuai dokumen serah terima. | `petugas_demo` |
| Pengawas/Korektor | Kepala (`kepala`) | Mengelola data barang, membatalkan nota yang salah beserta alasannya, dan mengelola akun. | `kepala_demo` |
| Pengambil Keputusan | Owner (`owner`) | Membaca indikator pemakaian dan stok untuk menetapkan pembelian. Baca-saja untuk data bisnis. | `owner_demo` |

Satu akun memegang satu peran, disimpan di kolom `pengguna.peran`. Fungsi backend membaca ulang peran dan status aktif akun dari database pada setiap tindakan, sehingga perubahan peran atau pemblokiran langsung berlaku.

## 2 Matriks hak akses

| Tindakan | Petugas | Kepala | Owner | Diperiksa di | Alasan bisnis |
| --- | --- | --- | --- | --- | --- |
| Lihat data master dan riwayat operasional | Ya | Ya | Tidak | menu per peran di app.py | Petugas dan Kepala bekerja dengan nota harian. Owner cukup membaca ringkasan di dasbor. |
| Catat transaksi baru | Ya | Ya | Tidak | `database.simpan_nota` | Nota dicatat oleh orang yang menyerahkan atau menerima barang. Owner tidak mengerjakan transaksi harian. |
| Ubah data master | Tidak | Ya | Tidak | `database.ubah_harga, tambah_barang, atur_aktif` | Harga dan batas minimum memengaruhi nilai pemakaian dan daftar prioritas, jadi hanya penanggung jawab gudang yang mengubahnya. |
| Batalkan transaksi (dengan alasan) | Tidak | Ya | Tidak | `database.batalkan_nota` | Pembatalan mengembalikan stok, jadi dilakukan pengawas dan selalu disertai alasan yang tercatat. |
| Kelola akun pengguna | Tidak | Ya | Tidak | `keamanan.daftar_akun, buat_akun_terkelola` | Kepala mengetahui siapa saja staf yang masih bertugas dan perlu diblokir. |
| Baca Dasbor Keputusan Bisnis dan unduh CSV | Tidak | Tidak | Ya | `laporan_owner.data_dasbor, ekspor_csv` | Dasbor dirancang untuk keputusan pembelian oleh Owner. Petugas dan Kepala memakai Dasbor Periode operasional. |
| Ganti sandi sendiri | Ya | Ya | Ya | `keamanan.ganti_sandi` | Setiap orang bertanggung jawab atas sandinya sendiri. |

Cara kami memastikan matriks ini benar: setiap sel tindakan diuji dengan memanggil fungsi backend memakai akun tiap peran pada salinan database simulasi. **Ya** berarti fungsi berjalan; **Tidak** berarti fungsi menolak dengan `PermissionError` sebelum data diubah. Baris pertama berasal dari menu yang tampil setelah login.

Pemeriksaan dilakukan di sisi server, bukan hanya dengan menyembunyikan menu:

- Fungsi tulis di `database.py` membuka koneksi lewat `koneksi_tulis(pelaku, ...)`. Fungsi ini memanggil `wajib_peran`, yang mengambil peran terbaru dari tabel `pengguna`, lalu menolak bila peran tidak diizinkan.
- Fungsi `laporan_owner.data_dasbor` hanya menerima akun Owner dan membuka koneksi dengan `PRAGMA query_only = ON`, sehingga dasbor tidak mungkin mengubah data.
- Menu tiap peran: Petugas: Beranda, Data Barang, Catat Nota, Riwayat dan Rekap, Dasbor Periode, Ganti Sandi; Kepala: Beranda, Data Barang, Catat Nota, Riwayat dan Rekap, Dasbor Periode, Ganti Sandi, Kelola Akun; Owner: Dasbor Owner, Ganti Sandi.

## 3 Skenario uji penolakan akses

Tiga skenario berikut juga masuk ke dokumen hasil pengujian (`docs/03_hasil_pengujian`).

**Skenario P1**

```text
Akun dan peran       : petugas_demo (Petugas)
Tindakan terlarang   : Membatalkan nota NK-002
Hasil diharapkan     : Ditolak dengan pesan "Akun tidak memiliki izin untuk tindakan ini."
Data yang tetap sama : Status nota NK-002 tetap 'aktif'; stok Kertas A4 tetap 8 rim
```

**Skenario P2**

```text
Akun dan peran       : owner_demo (Owner)
Tindakan terlarang   : Mencatat nota keluar NK-OWNER berisi 1 rim Kertas A4
Hasil diharapkan     : Ditolak dengan pesan "Akun tidak memiliki izin untuk tindakan ini."
Data yang tetap sama : Jumlah nota tetap 209; total stok semua barang tetap 2342
```

**Skenario P3**

```text
Akun dan peran       : kepala_demo (Kepala)
Tindakan terlarang   : Membuka data Dasbor Owner lewat fungsi data_dasbor
Hasil diharapkan     : Ditolak dengan pesan "Akun tidak memiliki izin untuk tindakan ini."
Data yang tetap sama : Tidak ada data yang dibaca maupun diubah
```

## 4 Empat pertanyaan uji dasbor

| Pertanyaan | Jawaban untuk kasus Persediaan ATK |
| --- | --- |
| 01 Siapa pembacanya dan keputusan apa yang diambil? | Owner (pemilik usaha). Keputusannya: barang apa yang perlu dibeli lebih dulu dan berapa anggarannya, serta unit kerja mana yang pemakaiannya perlu ditinjau. |
| 02 Apa definisi/rumus tiap KPI dan dari mana tabel sumbernya? | Empat KPI pada Bagian 5. Pemakaian dihitung dari `nota` dan `rincian_nota` (hanya nota keluar berstatus aktif); kondisi stok dihitung dari `barang` (hanya barang aktif). |
| 03 Periode mana yang dipakai, mana KPI saat ini, dan bagaimana pembanding setaranya? | Owner memilih bulan laporan: bulan penuh, atau bulan berjalan sampai hari ini. Nilai pemakaian mengikuti bulan itu dan dibandingkan dengan bulan sebelumnya pada rentang tanggal yang sama. Tiga KPI stok selalu menunjukkan kondisi saat ini dan tidak berubah bila bulan diganti (Bagian 6). |
| 04 Tindakan apa yang dipilih jika angka berubah dan bagaimana mengecek hasilnya? | Barang di daftar prioritas dicek stok fisik dan pesanan berjalannya, lalu dibeli mulai dari yang habis dan banyak dipakai. Hasilnya dicek pada dasbor bulan berikutnya: barang itu keluar dari daftar prioritas dan KPI barang habis turun (Bagian 8). |

## 5 Daftar KPI

| KPI | Jenis | Rumus | Tabel sumber |
| --- | --- | --- | --- |
| Nilai pemakaian ATK | Periode terpilih | Jumlah `jumlah × harga_saat_transaksi` untuk nota keluar berstatus aktif dengan tanggal di dalam periode | `nota`, `rincian_nota` |
| Jenis barang habis | Kondisi saat ini | Banyaknya barang aktif dengan `stok = 0` | `barang` |
| Jenis barang di batas minimum | Kondisi saat ini | Banyaknya barang aktif dengan `0 < stok ≤ stok_minimum` | `barang` |
| Estimasi nilai stok saat ini | Kondisi saat ini | Jumlah `stok × harga` untuk barang aktif | `barang` |

Nilai pemakaian adalah nilai barang yang keluar, bukan uang yang dibelanjakan. Estimasi nilai stok memakai harga master saat ini, bukan nilai persediaan menurut akuntansi. Pendukung KPI di halaman dasbor:

- grafik batang tren nilai pemakaian hingga enam bulan terakhir, dengan sumbu nilai mulai dari nol;
- daftar prioritas pembelian, yaitu barang aktif yang habis atau di batas minimum;
- peringkat unit penerima dan peringkat barang menurut nilai pemakaian;
- tombol **Unduh CSV nota periode** berisi nota keluar aktif yang membentuk kartu nilai pemakaian.

## 6 Periode, KPI saat ini, dan pembanding setara

Data simulasi berisi 200 nota dari 13 September 2026 sampai 13 Desember 2026 (40 nota masuk, 160 nota keluar, 8 di antaranya dibatalkan Kepala), ditambah nota contoh dan skenario KPI. Tanggal hari ini pada simulasi: 13 Desember 2026.

Aturan pembanding:

- Bulan penuh dibandingkan dengan bulan sebelumnya yang juga penuh.
- Bulan berjalan sampai tanggal *t* dibandingkan dengan tanggal 1 sampai *t* bulan sebelumnya.
- Bila tanggal *t* tidak ada di bulan sebelumnya (misalnya 31 Desember dibanding November), pembanding tidak dihitung.
- Bila tidak ada pembanding, dasbor menulis "Tidak ada data pembanding untuk rentang yang setara di bulan sebelumnya". Bila pembanding bernilai Rp0, nilainya tetap ditulis tetapi persentase perubahan tidak ditampilkan, sehingga tidak ada pembagian dengan nol.
- Saat dasbor dibuka, bulan yang terpilih adalah bulan penuh terakhir, bukan bulan berjalan.

| Bulan dipilih | Periode | Nilai pemakaian | Pembanding | Nilai pembanding | Perubahan |
| --- | --- | --- | --- | --- | --- |
| Desember 2026 (berjalan) | 1 Desember 2026 – 13 Desember 2026 | Rp9.665.000 | 1 November 2026 – 13 November 2026 | Rp8.679.000 | +11,4% |
| November 2026 (penuh) | 1 November 2026 – 30 November 2026 | Rp19.767.000 | 1 Oktober 2026 – 31 Oktober 2026 | Rp18.596.000 | +6,3% |
| Oktober 2026 (penuh) | 1 Oktober 2026 – 31 Oktober 2026 | Rp18.596.000 | 1 September 2026 – 30 September 2026 | Rp13.657.500 | +36,2% |
| September 2026 (penuh) | 1 September 2026 – 30 September 2026 | Rp13.657.500 | 1 Agustus 2026 – 31 Agustus 2026 | tidak ada data | tidak ditampilkan |

Bulan tanpa transaksi, misalnya Agustus 2026, tidak muncul di pilihan bulan. Bila fungsi dasbor dipanggil untuk bulan itu, hasilnya 0 nota, nilai Rp0, tanpa pembanding, dan CSV berisi 0 baris data. Halaman dasbor menampilkan pesan "Belum ada nota keluar aktif pada periode terpilih".

Bukti bahwa filter bulan hanya mengubah KPI periode:

| Bulan dipilih | Nilai pemakaian (periode) | Barang habis | Di batas minimum | Estimasi nilai stok |
| --- | --- | --- | --- | --- |
| Desember 2026 | Rp9.665.000 | 2 | 2 | Rp57.348.000 |
| November 2026 | Rp19.767.000 | 2 | 2 | Rp57.348.000 |
| Oktober 2026 | Rp18.596.000 | 2 | 2 | Rp57.348.000 |
| September 2026 | Rp13.657.500 | 2 | 2 | Rp57.348.000 |

Nilai pemakaian berubah mengikuti bulan, sedangkan tiga KPI kondisi saat ini tetap sama di semua bulan.

## 7 Kesesuaian kartu KPI, grafik, tabel, dan CSV

Kartu, grafik, tabel peringkat, dan CSV dibaca dari kueri dengan syarat yang sama (nota keluar, status aktif, tanggal di dalam periode) dalam satu snapshot database. Nota batal tidak ikut dihitung.

| Bulan | Kartu nilai pemakaian | Batang grafik bulan itu | Jumlah tabel peringkat unit | Total kolom nilai CSV | Baris CSV = jumlah nota | Nota batal di periode (tidak dihitung) |
| --- | --- | --- | --- | --- | --- | --- |
| Desember 2026 | Rp9.665.000 | Rp9.665.000 | Rp9.665.000 | Rp9.665.000 | 23 = 23 | 1 |
| November 2026 | Rp19.767.000 | Rp19.767.000 | Rp19.767.000 | Rp19.767.000 | 53 = 53 | 4 |
| Oktober 2026 | Rp18.596.000 | Rp18.596.000 | Rp18.596.000 | Rp18.596.000 | 52 = 52 | 2 |
| September 2026 | Rp13.657.500 | Rp13.657.500 | Rp13.657.500 | Rp13.657.500 | 30 = 30 | 2 |

Tiga baris pertama CSV Desember 2026:

```text
kode_nota,tanggal,unit_penerima,jumlah_baris,nilai
SIM-KPI-N04,2026-12-01,Simulasi Akademik,4,1108500
SIM-P14-N174,2026-12-01,Simulasi Akademik,5,818500
SIM-P14-N175,2026-12-01,Simulasi Akademik,3,44000
```

## 8 Contoh keputusan dari data simulasi

Bulan yang dibaca: Desember 2026, sampai 13 Desember 2026.

Yang terbaca dari dasbor:

- Nilai pemakaian 1 Desember 2026 – 13 Desember 2026 sebesar Rp9.665.000, berubah +11,4% dibanding rentang yang sama bulan lalu (Rp8.679.000).
- Daftar prioritas berisi 4 barang: Label Arsip A4 (habis); Tinta Printer Hitam (habis); Buku Agenda (stok 10, batas minimum 10 buah); Pita Perekat Bening (stok 5, batas minimum 8 rol).
- Tinta Printer Hitam habis, padahal termasuk lima barang dengan nilai pemakaian tertinggi bulan ini (Rp858.000).
- Unit dengan nilai pemakaian terbesar adalah Simulasi Keuangan (Rp4.113.000 dari 7 nota). Dalam 13 hari, nilainya sudah melebihi pemakaian unit ini selama sebulan penuh November 2026 (Rp3.723.500, peringkat 3).

Keputusan dan tindak lanjut:

1. Kepala mengecek stok fisik dan pesanan yang sedang berjalan untuk 4 barang di daftar prioritas. Hasilnya dipakai untuk menetapkan jumlah pesanan.
2. Urutan pembelian: Tinta Printer Hitam, Label Arsip A4, Buku Agenda, Pita Perekat Bening. Barang yang habis dan banyak dipakai didahulukan.
3. Owner meminta Simulasi Keuangan menjelaskan kenaikan pemakaiannya sebelum batas permintaan bulan berikutnya ditetapkan.
4. Cara mengecek hasil: setelah barang datang dan nota masuk dicatat, barang tersebut harus keluar dari daftar prioritas dan KPI jenis barang habis turun menjadi 0. Pada dasbor bulan berikutnya, Owner membandingkan peringkat unit untuk melihat apakah pemakaian unit yang ditinjau sudah turun.
