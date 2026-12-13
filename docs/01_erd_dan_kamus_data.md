# 01 ERD dan Kamus Data: Sistem Persediaan ATK

> **Contoh jawaban UAS.** Dokumen ini menunjukkan contoh isi `docs/01_erd_dan_kamus_data` untuk studi kasus acuan Persediaan ATK. Kelompok menyusun dokumen sendiri dari skema aktual aplikasinya. Nama tabel, kolom, dan alasan di sini tidak berlaku untuk studi kasus lain, jadi jangan disalin.

## 1 Ringkasan rancangan

Basis data aplikasi memakai SQLite dengan 5 tabel dan 5 relasi. Foreign key diaktifkan pada setiap koneksi (`PRAGMA foreign_keys = ON`).

| Tabel | Jumlah kolom | Isi |
| --- | --- | --- |
| `kategori` | 2 | Kelompok barang, misalnya Kertas atau Alat Tulis. |
| `barang` | 9 | Data master barang ATK beserta stok saat ini dan batas stok minimum. |
| `nota` | 10 | Identitas transaksi barang masuk (dari pemasok) atau keluar (ke unit penerima), termasuk jejak pembuat dan pembatalnya. |
| `rincian_nota` | 5 | Baris barang pada satu nota. Total nota tidak disimpan, tetapi dihitung dari baris ini. |
| `pengguna` | 7 | Akun yang dapat masuk ke aplikasi beserta perannya (petugas, kepala, owner). |

## 2 Perubahan dibanding ERD UTS

ERD UTS hanya memuat 2 tabel: `barang`, `kategori`. Perubahan berikut ditambahkan untuk memenuhi ketentuan UAS.

| Perubahan | Tabel/kolom | Alasan bisnis | Ketentuan |
| --- | --- | --- | --- |
| Kolom baru di **barang** | `harga` | Dibutuhkan untuk menghitung nilai pemakaian dan nilai stok di dasbor. | U08, U11 |
| Kolom baru di **barang** | `aktif` | Barang yang punya riwayat nota diarsipkan, bukan dihapus. | - |
| Tabel baru **nota** | `id_nota`, `kode_nota`, `jenis`, `tanggal`, `pihak` | Mencatat barang masuk dan keluar sehingga stok berubah lewat transaksi, bukan diketik manual. | U02, U11 |
| Tabel baru **rincian_nota** | `id_rincian`, `id_nota`, `id_barang`, `jumlah`, `harga_saat_transaksi` | Satu nota dapat memuat beberapa barang; harga saat transaksi dibekukan per baris. | U11 |
| Tabel baru **pengguna** | `id_pengguna`, `nama_pengguna`, `nama_lengkap`, `peran`, `garam`, `hash_sandi`, `aktif` | Login dengan akun sendiri dan sandi ter-hash; peran menentukan izin. | U03, U04 |
| Kolom jejak di **nota** | `status` | Pembatalan tanpa hapus fisik (soft-cancel). | U02 |
| Kolom jejak di **nota** | `alasan_batal` | Alasan pembatalan wajib tercatat. | U02, U06 |
| Kolom jejak di **nota** | `dibuat_oleh`, `dibatalkan_oleh`, `dibatalkan_pada` | Jejak aktivitas: siapa yang mencatat, siapa yang membatalkan, dan kapan nota dibatalkan. | U02, U06 |

## 3 Gambar ERD

![ERD Sistem Persediaan ATK](erd/erd-persediaan-atk.png)

Berkas sumber gambar: `docs/erd/erd-persediaan-atk.drawio` (dibuka dengan draw.io).

Cara membaca: garis ditarik dari kunci utama (PK) tabel induk ke kunci asing (FK) tabel anak. Ujung garis memakai notasi kaki gagak: garis tegak berarti tepat satu, lingkaran berarti boleh nol, dan kaki gagak berarti banyak. Bagian berwarna kuning adalah tambahan untuk akun, peran, dan jejak aktivitas.

## 4 Daftar relasi

| Tabel induk (PK) | Tabel anak (FK) | Kardinalitas | Bila induk dihapus | Makna bisnis |
| --- | --- | --- | --- | --- |
| `kategori.id_kategori` | `barang.id_kategori` | 1 kategori : 0 sampai banyak barang | ditolak (RESTRICT) | Satu kategori menaungi banyak barang. |
| `barang.id_barang` | `rincian_nota.id_barang` | 1 barang : 0 sampai banyak rincian | ditolak (RESTRICT) | Satu barang dapat muncul di banyak nota, tetapi sekali saja per nota. |
| `nota.id_nota` | `rincian_nota.id_nota` | 1 nota : 1 sampai banyak rincian | ditolak (RESTRICT) | Nota tanpa barang ditolak fungsi periksa_isi_nota. |
| `pengguna.id_pengguna` | `nota.dibuat_oleh` | 1 pengguna : 0 sampai banyak nota | ditolak (RESTRICT) | Setiap nota baru mencatat akun pembuatnya. |
| `pengguna.id_pengguna` | `nota.dibatalkan_oleh` | 0 atau 1 pengguna : 0 sampai banyak nota | ditolak (RESTRICT) | Nota aktif belum punya pembatal. |

## 5 Kamus data

Kolom **Wajib** berarti `NOT NULL` atau kunci utama. Semua bilangan bulat disimpan sebagai `INTEGER`; tanggal disimpan sebagai teks berformat ISO (`TEXT`).

### 5.1 Tabel `kategori`

Kelompok barang, misalnya Kertas atau Alat Tulis.

| Kolom | Tipe | Wajib | Nilai awal | Kunci | Aturan | Keterangan |
| --- | --- | --- | --- | --- | --- | --- |
| `id_kategori` | INTEGER | Ya | - | PK | Dibuat otomatis | Nomor unik kategori. |
| `nama_kategori` | TEXT | Ya | - | UNIQUE | Tidak boleh kosong; huruf besar-kecil dianggap sama | Nama kelompok barang. |

### 5.2 Tabel `barang`

Data master barang ATK beserta stok saat ini dan batas stok minimum.

| Kolom | Tipe | Wajib | Nilai awal | Kunci | Aturan | Keterangan |
| --- | --- | --- | --- | --- | --- | --- |
| `id_barang` | INTEGER | Ya | - | PK | Dibuat otomatis | Nomor unik barang. |
| `kode_barang` | TEXT | Ya | - | UNIQUE | Tidak boleh kosong; disimpan dalam huruf besar | Kode barang yang dipakai di gudang, misalnya ATK-01. |
| `nama_barang` | TEXT | Ya | - | - | Tidak boleh kosong | Nama barang, misalnya Kertas A4. |
| `id_kategori` | INTEGER | Ya | - | FK → kategori | Harus ada di tabel kategori | Kategori tempat barang dikelompokkan. |
| `satuan` | TEXT | Ya | - | - | Tidak boleh kosong | Satuan hitung: rim, buah, pak, dan sebagainya. |
| `harga` | INTEGER | Ya | 0 | - | Bilangan bulat, minimal 0 | Harga satuan saat ini dalam rupiah. Hanya Kepala yang boleh mengubahnya. |
| `stok` | INTEGER | Ya | 0 | - | Bilangan bulat, minimal 0 | Jumlah barang tersedia saat ini. Tidak diisi manual, tetapi berubah setiap nota disimpan atau dibatalkan. |
| `stok_minimum` | INTEGER | Ya | 0 | - | Bilangan bulat, minimal 0 | Batas stok. Barang aktif dengan stok sama dengan atau di bawah angka ini masuk daftar prioritas pembelian di dasbor Owner. |
| `aktif` | INTEGER | Ya | 1 | - | 0 atau 1 | 1 = masih dipakai, 0 = diarsipkan. Barang yang sudah punya riwayat nota dinonaktifkan, tidak dihapus. |

### 5.3 Tabel `nota`

Identitas transaksi barang masuk (dari pemasok) atau keluar (ke unit penerima), termasuk jejak pembuat dan pembatalnya.

| Kolom | Tipe | Wajib | Nilai awal | Kunci | Aturan | Keterangan |
| --- | --- | --- | --- | --- | --- | --- |
| `id_nota` | INTEGER | Ya | - | PK | Dibuat otomatis | Nomor unik nota. |
| `kode_nota` | TEXT | Ya | - | UNIQUE | Tidak boleh kosong; disimpan dalam huruf besar | Nomor nota yang tertulis di dokumen, misalnya NK-001. |
| `jenis` | TEXT | Ya | - | - | 'masuk' atau 'keluar' | Nota masuk menambah stok; nota keluar mengurangi stok. |
| `tanggal` | TEXT | Ya | - | - | Format TTTT-BB-HH, diperiksa fungsi periksa_isi_nota | Tanggal transaksi. Kolom ini yang dipakai filter periode di dasbor. |
| `pihak` | TEXT | Ya | - | - | Tidak boleh kosong | Pemasok (nota masuk) atau unit penerima (nota keluar). |
| `status` | TEXT | Ya | 'aktif' | - | 'aktif' atau 'dibatalkan' | Nota batal tetap disimpan dan tidak dihitung pada rekap maupun KPI. |
| `alasan_batal` | TEXT | Ya | '' | - | Wajib diisi saat membatalkan | Alasan pembatalan. Kosong selama nota aktif. |
| `dibuat_oleh` | INTEGER | Tidak | - | FK → pengguna | Harus ada di tabel pengguna; diisi dari akun yang sedang login | Pencatat nota. Boleh kosong hanya untuk nota lama yang dibuat sebelum aplikasi memakai login. |
| `dibatalkan_oleh` | INTEGER | Tidak | - | FK → pengguna | Harus ada di tabel pengguna; hanya akun Kepala yang dapat mengisinya | Pembatal nota. Kosong selama nota aktif. |
| `dibatalkan_pada` | TEXT | Tidak | - | - | Diisi otomatis oleh server saat pembatalan | Tanggal dan jam pembatalan (TTTT-BB-HH JJ:MM:DD). Kosong selama nota aktif. |

### 5.4 Tabel `rincian_nota`

Baris barang pada satu nota. Total nota tidak disimpan, tetapi dihitung dari baris ini.

| Kolom | Tipe | Wajib | Nilai awal | Kunci | Aturan | Keterangan |
| --- | --- | --- | --- | --- | --- | --- |
| `id_rincian` | INTEGER | Ya | - | PK | Dibuat otomatis | Nomor unik baris nota. |
| `id_nota` | INTEGER | Ya | - | FK → nota | Harus ada di tabel nota | Nota pemilik baris ini. |
| `id_barang` | INTEGER | Ya | - | FK → barang | Harus ada di tabel barang | Barang pada baris ini. |
| `jumlah` | INTEGER | Ya | - | - | Bilangan bulat, minimal 1 | Banyaknya barang pada baris ini. |
| `harga_saat_transaksi` | INTEGER | Ya | - | - | Bilangan bulat, minimal 0 | Salinan barang.harga saat nota disimpan, agar nilai nota lama tidak berubah ketika harga naik. |

Kunci unik gabungan: `(id_nota, id_barang)`, sehingga satu barang hanya sekali pada satu nota.

### 5.5 Tabel `pengguna`

Akun yang dapat masuk ke aplikasi beserta perannya (petugas, kepala, owner).

| Kolom | Tipe | Wajib | Nilai awal | Kunci | Aturan | Keterangan |
| --- | --- | --- | --- | --- | --- | --- |
| `id_pengguna` | INTEGER | Ya | - | PK | Dibuat otomatis | Nomor unik akun. |
| `nama_pengguna` | TEXT | Ya | - | UNIQUE | Tidak boleh kosong; huruf besar-kecil dianggap sama | Nama untuk login. |
| `nama_lengkap` | TEXT | Ya | - | - | Tidak boleh kosong | Nama yang tampil di riwayat sebagai pembuat atau pembatal. |
| `peran` | TEXT | Ya | - | - | 'petugas', 'kepala', atau 'owner' | Menentukan tindakan yang diizinkan. Satu akun memegang satu peran. |
| `garam` | TEXT | Ya | - | - | 32 karakter heksadesimal acak, berbeda tiap akun | Garam (salt) untuk hash sandi. |
| `hash_sandi` | TEXT | Ya | - | - | PBKDF2-HMAC-SHA256, 200.000 putaran; sandi minimal 8 karakter | Hasil hash sandi. Sandi asli tidak pernah disimpan. |
| `aktif` | INTEGER | Ya | 1 | - | 0 atau 1 | 1 = boleh login, 0 = diblokir tanpa menghapus jejaknya di nota. |

## 6 Aturan bisnis dan tempat penjaganya

Sebagian aturan dijaga langsung oleh basis data, sebagian lagi oleh fungsi backend di `database.py` sebelum data ditulis. Pemeriksaan izin tidak bergantung pada menu yang disembunyikan di tampilan.

| Aturan bisnis | Dijaga basis data | Dijaga fungsi backend |
| --- | --- | --- |
| Stok tidak boleh negatif | CHECK stok >= 0 | _simpan_satu_baris dan batalkan_nota mengurangi stok hanya bila stok cukup |
| Satu barang hanya sekali per nota | UNIQUE (id_nota, id_barang) | periksa_isi_nota menolak barang ganda |
| Nota minimal berisi satu barang | - | periksa_isi_nota |
| Nota tidak dihapus; pembatalan menyimpan pembatal, waktu, dan alasan | FK rincian_nota ke nota memakai ON DELETE RESTRICT | Tidak ada fungsi untuk menghapus nota; batalkan_nota mengubah status, mengisi jejak, dan mengembalikan stok dalam satu transaksi |
| Hanya Kepala yang membatalkan nota dan mengubah data master | - | koneksi_tulis(pelaku, "kepala") memeriksa peran terbaru dari tabel pengguna |
| Owner hanya membaca dasbor dan tidak mencatat transaksi | - | simpan_nota hanya mengizinkan peran petugas dan kepala |
| Akun yang diblokir tidak dapat bertindak | pengguna.aktif | pengguna_aktif hanya mengambil akun dengan aktif = 1 |
| Nama pengguna tidak kembar | UNIQUE nama_pengguna (COLLATE NOCASE) | - |

## 7 Pemeriksaan kesesuaian ERD dengan kode

Agar ERD dan kamus data tidak tertinggal dari kode, kami membuat database baru dengan `isi_contoh.py`, lalu menjalankan skrip `cek_skema.py` berikut dan mencocokkan hasilnya dengan gambar ERD dan Bagian 5.

```python
import sqlite3

conn = sqlite3.connect("atk.db")
tabel = conn.execute("SELECT name FROM sqlite_master WHERE type = 'table' "
                     "AND name NOT LIKE 'sqlite_%' ORDER BY name").fetchall()
for (nama,) in tabel:
    kolom = [r[1] for r in conn.execute(f"PRAGMA table_info({nama})")]
    fk = [f"{r[3]} -> {r[2]}.{r[4]}" for r in conn.execute(f"PRAGMA foreign_key_list({nama})")]
    print(f"{nama}: {', '.join(kolom)}")
    print(f"  FK: {'; '.join(fk) or '-'}")
```

Hasil:

```text
barang: id_barang, kode_barang, nama_barang, id_kategori, satuan, harga, stok, stok_minimum, aktif
  FK: id_kategori -> kategori.id_kategori
kategori: id_kategori, nama_kategori
  FK: -
nota: id_nota, kode_nota, jenis, tanggal, pihak, status, alasan_batal, dibuat_oleh, dibatalkan_oleh, dibatalkan_pada
  FK: dibatalkan_oleh -> pengguna.id_pengguna; dibuat_oleh -> pengguna.id_pengguna
pengguna: id_pengguna, nama_pengguna, nama_lengkap, peran, garam, hash_sandi, aktif
  FK: -
rincian_nota: id_rincian, id_nota, id_barang, jumlah, harga_saat_transaksi
  FK: id_barang -> barang.id_barang; id_nota -> nota.id_nota
```

Hasil cocok dengan ERD: 5 tabel, nama kolom sama, dan 5 foreign key mengarah ke tabel yang benar.
