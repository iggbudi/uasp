"""Aplikasi persediaan ATK dengan login pengguna."""
from datetime import date
import sqlite3
import streamlit as st
import data_awal
import database as db
import keamanan
import laporan
import laporan_owner

st.set_page_config(page_title="Administrasi ATK", layout="wide")


@st.cache_resource(show_spinner="Menyiapkan data simulasi...")
def siapkan_data_simulasi():
    # Dijalankan sekali per proses server; sesi lain menunggu sampai database siap.
    return data_awal.siapkan_jika_belum_ada()


if data_awal.diaktifkan():
    siapkan_data_simulasi()
db.init_db()
st.session_state.setdefault("keranjang", [])
st.session_state.setdefault("pengguna", None)


def selesai(pesan):
    st.session_state["pesan_sukses"] = pesan
    st.rerun()


def rupiah(nilai):
    return "Rp" + f"{nilai:,}".replace(",", ".")


def id_aktif():
    return st.session_state["pengguna"]["id_pengguna"]


def tabel_barang(rows):
    if not rows:
        st.info("Tidak ada barang untuk ditampilkan.")
        return
    st.dataframe([{
        "Kode": r["kode_barang"], "Nama": r["nama_barang"],
        "Kategori": r["nama_kategori"], "Harga": rupiah(r["harga"]),
        "Stok": r["stok"], "Minimum": r["stok_minimum"],
        "Satuan": r["satuan"], "Status": r["status"],
    } for r in rows], hide_index=True, width="stretch")


def beranda():
    st.title("Administrasi Persediaan ATK")
    jenis, rendah = db.ringkasan()
    kiri, kanan = st.columns(2)
    kiri.metric("Jenis barang aktif", jenis)
    kanan.metric("Barang perlu ditambah", rendah)
    selisih = db.periksa_selisih_stok()
    if selisih:
        st.error("Ada stok yang tidak cocok dengan riwayat nota aktif.")
        st.dataframe(selisih, hide_index=True, width="stretch")
    st.subheader("Barang dengan stok rendah")
    tabel_barang([r for r in db.daftar_barang()
                  if r["status"] == "Perlu ditambah"])


def form_kategori():
    with st.form("form_kategori"):
        nama = st.text_input("Nama kategori", key="kategori_baru")
        simpan = st.form_submit_button("Simpan Kategori")
    if simpan:
        try:
            db.tambah_kategori(nama, pelaku=id_aktif())
            selesai("Kategori berhasil ditambahkan.")
        except (ValueError, PermissionError) as exc:
            st.error(str(exc))
        except sqlite3.IntegrityError:
            st.error("Nama kategori sudah dipakai.")


def form_barang():
    kategori = {k["id_kategori"]: k["nama_kategori"]
                for k in db.daftar_kategori()}
    if not kategori:
        st.info("Isi kategori terlebih dahulu.")
        return
    with st.form("form_barang"):
        kode = st.text_input("Kode barang", key="barang_kode")
        nama = st.text_input("Nama barang", key="barang_nama")
        pilih = st.selectbox(
            "Kategori", list(kategori),
            format_func=kategori.get, key="barang_kategori")
        satuan = st.selectbox("Satuan", ["buah", "rim", "pak", "kotak"],
                              key="barang_satuan")
        harga = st.number_input("Harga", min_value=0, step=500,
                                key="barang_harga")
        minimum = st.number_input("Stok minimum", min_value=0, step=1,
                                  key="barang_minimum")
        simpan = st.form_submit_button("Simpan Barang")
    if simpan:
        try:
            db.tambah_barang(kode, nama, pilih, satuan,
                             int(harga), int(minimum), pelaku=id_aktif())
            selesai("Barang berhasil ditambahkan.")
        except (ValueError, PermissionError) as exc:
            st.error(str(exc))
        except sqlite3.IntegrityError:
            st.error("Kode barang sudah dipakai.")


def form_ubah_barang(rows):
    if not rows:
        st.info("Belum ada barang.")
        return
    data = {r["id_barang"]: r for r in rows}
    pilih = st.selectbox(
        "Pilih barang", list(data), key="ubah_pilih",
        format_func=lambda i: f"{data[i]['kode_barang']} | "
                              f"{data[i]['nama_barang']}")
    barang = data[pilih]
    harga = st.number_input("Harga baru", min_value=0, step=500,
                            value=barang["harga"], key=f"harga_{pilih}")
    if st.button("Simpan Harga"):
        try:
            db.ubah_harga(pilih, int(harga), pelaku=id_aktif())
            selesai("Harga berhasil diperbarui.")
        except (ValueError, PermissionError) as exc:
            st.error(str(exc))
    label = "Nonaktifkan" if barang["aktif"] else "Aktifkan Lagi"
    if st.button(label):
        try:
            db.atur_aktif(pilih, not barang["aktif"], pelaku=id_aktif())
            selesai("Status barang berhasil diperbarui.")
        except PermissionError as exc:
            st.error(str(exc))


def halaman_barang():
    st.title("Data Barang")
    rows = db.daftar_barang()
    if st.session_state["pengguna"]["peran"] != "kepala":
        st.info("Petugas dapat melihat data barang. Perubahan dilakukan kepala.")
        tabel_barang(rows)
        return
    tindakan = st.radio("Tindakan",
        ["Tambah Kategori", "Tambah Barang", "Ubah Harga atau Status"],
        horizontal=True, key="aksi_barang")
    if tindakan == "Tambah Kategori":
        form_kategori()
    elif tindakan == "Tambah Barang":
        form_barang()
    else:
        form_ubah_barang(rows)
    st.subheader("Daftar persediaan")
    tabel_barang(rows)


def form_tambah_baris(barang):
    data = {b["id_barang"]: b for b in barang}
    with st.form("form_baris", clear_on_submit=True):
        pilih = st.selectbox(
            "Barang", list(data), key="baris_barang",
            format_func=lambda i: f"{data[i]['nama_barang']} "
                                  f"(stok {data[i]['stok']})")
        jumlah = st.number_input("Jumlah", min_value=1, step=1,
                                 key="baris_jumlah")
        tambah = st.form_submit_button("Tambahkan ke Nota")
    if tambah:
        st.session_state["keranjang"].append((pilih, int(jumlah)))
        st.rerun()


def halaman_catat():
    st.title("Catat Nota")
    barang = db.daftar_barang(hanya_aktif=True)
    if not barang:
        st.info("Belum ada barang aktif. Isi Data Barang dahulu.")
        return
    nama = {b["id_barang"]: b for b in barang}
    jenis = st.radio("Jenis nota", ["masuk", "keluar"], horizontal=True,
                     key="nota_jenis")
    kode = st.text_input("Kode nota", key="nota_kode")
    tanggal = st.date_input("Tanggal", value=date.today(),
                            key="nota_tanggal")
    label = "Pemasok" if jenis == "masuk" else "Unit penerima"
    pihak = st.text_input(label, key="nota_pihak")
    form_tambah_baris(barang)
    keranjang = [b for b in st.session_state["keranjang"] if b[0] in nama]
    if not keranjang:
        st.info("Nota belum berisi barang.")
        return
    st.dataframe([{"Barang": nama[i]["nama_barang"], "Jumlah": n,
                   "Satuan": nama[i]["satuan"]} for i, n in keranjang],
                 hide_index=True, width="stretch")
    kiri, kanan = st.columns(2)
    if kanan.button("Kosongkan Nota"):
        st.session_state["keranjang"] = []
        st.rerun()
    if kiri.button("Simpan Nota"):
        try:
            db.simpan_nota(kode, jenis, tanggal, pihak, keranjang, pelaku=id_aktif())
        except (ValueError, PermissionError) as exc:
            st.error(str(exc))
        except sqlite3.IntegrityError:
            st.error("Kode nota sudah dipakai. Gunakan kode lain.")
        else:
            st.session_state["keranjang"] = []
            selesai("Nota berhasil disimpan.")


def bagian_batal_nota(terpilih):
    if terpilih["status"] == "dibatalkan":
        st.warning(f"Nota dibatalkan: {terpilih['alasan_batal']}")
        return
    if st.session_state["pengguna"]["peran"] != "kepala":
        st.info("Hanya kepala yang boleh membatalkan nota.")
        return
    st.subheader("Batalkan Nota Terpilih")
    alasan = st.text_input("Alasan pembatalan",
                           key=f"alasan_{terpilih['id_nota']}")
    yakin = st.checkbox("Saya yakin ingin membatalkan nota ini",
                        key=f"yakin_{terpilih['id_nota']}")
    if st.button("Batalkan Nota", key=f"batal_{terpilih['id_nota']}"):
        if not yakin:
            st.warning("Centang konfirmasi sebelum membatalkan nota.")
            return
        try:
            db.batalkan_nota(terpilih["id_nota"], alasan, pelaku=id_aktif())
            selesai(f"Nota {terpilih['kode_nota']} berhasil dibatalkan.")
        except (ValueError, PermissionError) as exc:
            st.error(str(exc))


def halaman_riwayat():
    st.title("Riwayat dan Rekap Nota")
    if not db.daftar_nota():
        st.info("Belum ada nota.")
        return
    k1, k2, k3, k4 = st.columns(4)
    jenis = k1.selectbox("Jenis", ["Semua", "masuk", "keluar"],
                         key="flt_jenis")
    status = k2.selectbox("Status", ["Semua", "aktif", "dibatalkan"],
                          key="flt_status")
    dari = k3.date_input("Dari tanggal", value=date(2026, 11, 1),
                         key="flt_dari")
    akhir_bawaan = max(date(2026, 11, 30), date.today())
    sampai = k4.date_input("Sampai tanggal", value=akhir_bawaan,
                           key="flt_sampai")
    cari = st.text_input("Cari kode nota atau pihak", key="flt_cari")
    if dari > sampai:
        st.warning("Tanggal awal tidak boleh melebihi tanggal akhir.")
        return
    nota = db.daftar_nota(
        jenis=None if jenis == "Semua" else jenis,
        status=None if status == "Semua" else status,
        dari=dari.isoformat(), sampai=sampai.isoformat(), cari=cari)
    if not nota:
        st.info("Tidak ada nota yang sesuai filter.")
    else:
        st.dataframe([{
            "Kode": n["kode_nota"], "Jenis": n["jenis"],
            "Tanggal": n["tanggal"], "Pihak": n["pihak"],
            "Status": n["status"], "Baris": n["jumlah_baris"],
            "Total": rupiah(n["total"]), "Alasan Batal": n["alasan_batal"],
            "Dibuat oleh": n["pembuat"] or "Tidak tercatat",
            "Dibatalkan oleh": n["pembatal"] or "—",
            "Waktu batal": n["dibatalkan_pada"] or "—",
        } for n in nota], hide_index=True, width="stretch")
        st.download_button(
            "Unduh CSV", data=db.ekspor_nota_csv(nota),
            file_name="riwayat_nota.csv", mime="text/csv")
        # Label pilihan tidak memuat status: Streamlit tidak memperbarui label
        # yang sedang terpilih ketika status berubah setelah pembatalan.
        data = {n["id_nota"]: f"{n['kode_nota']} · {n['jenis']} · {n['tanggal']}"
                for n in nota}
        pilih = st.selectbox("Lihat rincian nota", list(data),
                             format_func=data.get, key="riwayat_pilih")
        st.dataframe([{
            "Kode": r["kode_barang"], "Nama": r["nama_barang"],
            "Jumlah": r["jumlah"],
            "Harga saat itu": rupiah(r["harga_saat_transaksi"]),
            "Subtotal": rupiah(r["subtotal"]),
        } for r in db.rincian_nota(pilih)],
            hide_index=True, width="stretch")
        terpilih = [n for n in nota if n["id_nota"] == pilih][0]
        st.write(f"Status: {terpilih['status']}")
        st.write(f"Dibuat oleh: {terpilih['pembuat'] or 'Tidak tercatat'}")
        if terpilih["status"] == "dibatalkan":
            st.write(f"Dibatalkan oleh: {terpilih['pembatal'] or 'Tidak tercatat'}")
            st.write(f"Waktu batal: {terpilih['dibatalkan_pada'] or 'Tidak tercatat'}")
        bagian_batal_nota(terpilih)
    st.subheader("Rekap Pemakaian per Unit Penerima")
    rekap = db.rekap_unit_penerima(dari.isoformat(), sampai.isoformat())
    if not rekap:
        st.info("Belum ada pemakaian pada rentang tanggal ini.")
    else:
        st.dataframe([{
            "Unit Penerima": r["pihak"], "Jumlah Nota": r["jumlah_nota"],
            "Total Barang": r["total_barang"],
            "Total Nilai": rupiah(r["total_nilai"]),
        } for r in rekap], hide_index=True, width="stretch")




def form_akun_pertama():
    st.title("Buat Akun Kepala Pertama")
    st.info("Belum ada akun pengguna. Buat akun kepala terlebih dahulu.")
    with st.form("form_akun_pertama", clear_on_submit=True):
        st.caption("Peran: Kepala (akun pertama)")
        nama_lengkap = st.text_input("Nama lengkap", key="awal_nama")
        nama = st.text_input("Nama pengguna", key="awal_pengguna")
        sandi = st.text_input("Sandi", type="password", key="awal_sandi")
        ulang = st.text_input("Ulangi sandi", type="password",
                              key="awal_ulang")
        simpan = st.form_submit_button("Buat Akun")
    if simpan:
        if sandi != ulang:
            st.error("Sandi dan ulangan sandi tidak sama.")
            return
        try:
            keamanan.buat_akun_pertama(nama, nama_lengkap, sandi)
            selesai("Akun kepala berhasil dibuat. Silakan masuk.")
        except (ValueError, PermissionError) as exc:
            st.error(str(exc))


def form_login():
    st.title("Masuk ke Aplikasi ATK")
    with st.form("form_login", clear_on_submit=True):
        nama = st.text_input("Nama pengguna", key="login_nama")
        sandi = st.text_input("Sandi", type="password", key="login_sandi")
        masuk = st.form_submit_button("Masuk")
    if masuk:
        try:
            st.session_state["pengguna"] = keamanan.periksa_login(
                nama, sandi)
        except ValueError as exc:
            st.error(str(exc))
        else:
            st.rerun()


def gerbang_login():
    """Hentikan aplikasi di sini bila belum ada pengguna yang masuk."""
    if st.session_state["pengguna"] is not None:
        with db.koneksi() as conn:
            akun = db.pengguna_aktif(conn, id_aktif())
        if akun is not None:
            st.session_state["pengguna"] = dict(akun)
            return
        st.session_state["pengguna"] = None
        st.session_state["keranjang"] = []
        st.warning("Sesi berakhir. Silakan masuk kembali.")
    if keamanan.ada_pengguna():
        form_login()
    else:
        form_akun_pertama()
    st.stop()


def keluar():
    st.session_state["pengguna"] = None
    st.session_state["keranjang"] = []
    st.rerun()


def halaman_ganti_sandi():
    st.title("Ganti Sandi")
    pengguna = st.session_state["pengguna"]
    with st.form("form_ganti_sandi", clear_on_submit=True):
        lama = st.text_input("Sandi lama", type="password",
                             key="sandi_lama")
        baru = st.text_input("Sandi baru", type="password",
                             key="sandi_baru")
        ulang = st.text_input("Ulangi sandi baru", type="password",
                              key="sandi_ulang")
        simpan = st.form_submit_button("Simpan Sandi Baru")
    if simpan:
        if baru != ulang:
            st.error("Sandi baru dan ulangannya tidak sama.")
            return
        try:
            keamanan.ganti_sandi(pengguna["id_pengguna"], lama, baru)
            selesai("Sandi berhasil diganti.")
        except ValueError as exc:
            st.error(str(exc))


def halaman_dasbor():
    st.title("Dasbor Periode")
    st.caption("Hanya nota keluar berstatus aktif. Tanggal awal dan akhir inklusif.")
    kiri, kanan = st.columns(2)
    dari = kiri.date_input("Awal periode", date(2026, 11, 1), key="dasbor_awal")
    sampai = kanan.date_input("Akhir periode", date(2026, 11, 30), key="dasbor_akhir")
    try:
        rows = laporan.rekap_periode(dari, sampai)
    except ValueError as exc:
        st.warning(str(exc))
        return
    jumlah, unit, nilai = laporan.indikator(rows)
    a, b, c = st.columns(3)
    a.metric("Nota keluar aktif", jumlah)
    b.metric("Unit penerima", unit)
    c.metric("Nilai pemakaian", rupiah(nilai))
    if not rows:
        st.info("Tidak ada nota keluar aktif pada periode ini.")
        return
    tabel = [{"Unit penerima": r["pihak"], "Jumlah nota": r["jumlah_nota"],
              "Nilai (Rp)": r["total_nilai"]} for r in rows]
    st.subheader("Nilai per unit penerima")
    st.bar_chart(tabel, x="Unit penerima", y="Nilai (Rp)", sort=False, height=220)
    st.dataframe(tabel, hide_index=True, width="stretch")
    st.download_button("Unduh Rekap CSV", laporan.ekspor_rekap(rows),
                       "rekap_pemakaian.csv", "text/csv")


def halaman_dasbor_owner():
    st.title("Dasbor Owner")
    st.caption("Pantau pemakaian ATK dan tentukan prioritas pembelian.")
    hari_ini = date.today()
    try:
        bulan = laporan_owner.pilihan_bulan(id_aktif(), hari_ini=hari_ini)
        filter_bulan, _ = st.columns([1, 2])
        dipilih = filter_bulan.selectbox("Bulan laporan", bulan, index=min(1, len(bulan)-1),
                                       format_func=laporan_owner.label_bulan)
        data = laporan_owner.data_dasbor(id_aktif(), dipilih, hari_ini=hari_ini)
    except (PermissionError, ValueError) as exc:
        st.error(str(exc))
        return

    periode = f"{data['awal']:%d/%m/%Y}–{data['akhir']:%d/%m/%Y}"
    keterangan = f"Bulan berjalan sampai hari ini · {periode}" if data['parsial'] else f"Periode penuh · {periode}"
    st.caption(f"{keterangan} · {data['jumlah_nota']} nota keluar aktif dari {data['jumlah_unit']} unit")
    sebelumnya = data['nilai_pembanding']
    delta = f"{data['nilai_pemakaian']/sebelumnya-1:+.1%}".replace('.', ',') if sebelumnya else None
    # Dua baris: KPI periode terpilih, lalu KPI kondisi saat ini. Empat kolom
    # dalam satu baris memotong angka rupiah pada layar laptop 1366 px.
    st.markdown("**KPI periode terpilih**")
    a, _ = st.columns(2)
    st.markdown("**KPI kondisi saat ini**")
    b, c, d = st.columns(3)
    a.metric("Nilai pemakaian ATK", rupiah(data['nilai_pemakaian']), delta=delta,
             delta_color="off", border=True, help="Nilai barang keluar aktif, bukan belanja kas.")
    b.metric("Jenis barang habis", data['stok_habis'], border=True,
             help="Barang aktif dengan stok nol saat ini.")
    c.metric("Jenis barang di batas minimum", data['stok_minimum'], border=True,
             help="Barang aktif dengan stok masih ada, tetapi sama dengan atau di bawah batas minimum.")
    d.metric("Estimasi nilai stok saat ini", rupiah(data['nilai_stok']), border=True,
             help="Stok barang aktif × harga master saat ini; bukan nilai persediaan akuntansi.")
    if sebelumnya is None:
        a.caption("Tidak ada data pembanding untuk rentang yang setara di bulan sebelumnya.")
    else:
        awal_b, akhir_b = data['pembanding_awal'], data['pembanding_akhir']
        a.caption(f"Pembanding {awal_b:%d/%m/%Y}–{akhir_b:%d/%m/%Y}: {rupiah(sebelumnya)}.")
    st.caption("Filter bulan hanya mengubah pemakaian. Status dan nilai stok selalu menunjukkan kondisi saat ini.")

    st.subheader("Daftar prioritas pembelian")
    if data['prioritas']:
        st.dataframe([{"Kode": r['kode_barang'], "Barang": r['nama_barang'], "Status": r['status'],
                       "Stok saat ini": r['stok'], "Batas minimum": r['stok_minimum'],
                       "Satuan": r['satuan']} for r in data['prioritas']], hide_index=True, width="stretch")
    else:
        st.info("Tidak ada barang aktif yang habis atau mencapai batas minimum.")

    st.subheader("Tren nilai pemakaian bulanan")
    if data['parsial']:
        st.caption("Batang bulan terakhir baru mencakup data sampai hari ini.")
    if any(r['nilai'] for r in data['tren']):
        tren = [{"Bulan": r['bulan'], "nilai": r['nilai'], "Pemakaian": rupiah(r['nilai'])}
                for r in data['tren']]
        st.vega_lite_chart(tren, {
            "mark": "bar", "height": 215,
            "encoding": {
                "x": {"field": "Bulan", "type": "ordinal", "axis": {"labelAngle": 0}},
                "y": {"field": "nilai", "type": "quantitative", "title": "Nilai (Rp)"},
                "tooltip": [{"field": "Bulan"}, {"field": "Pemakaian"}],
            },
        })
    else:
        st.info("Belum ada nilai pemakaian dalam rentang tren ini.")

    kiri, kanan = st.columns(2)
    kiri.subheader("Peringkat unit penerima")
    kanan.subheader("Peringkat barang")
    if data['per_unit']:
        kolom_rupiah = {"Nilai (Rp)": st.column_config.NumberColumn(format="localized")}
        kiri.dataframe([{"Unit": r['unit'], "Nota aktif": r['nota'], "Nilai (Rp)": r['nilai']}
                        for r in data['per_unit']], hide_index=True, width="stretch", column_config=kolom_rupiah)
        kanan.dataframe([{"Kode": r['kode_barang'], "Barang": r['nama_barang'], "Nilai (Rp)": r['nilai']}
                         for r in data['per_barang']], hide_index=True, width="stretch", column_config=kolom_rupiah)
    else:
        kiri.info("Belum ada nota keluar aktif pada periode terpilih.")
        kanan.info("Belum ada barang yang tercatat keluar pada periode terpilih.")

    st.subheader("Unduh data periode")
    st.caption(f"CSV berisi {data['jumlah_nota']} nota keluar aktif pada periode terpilih. "
               "Jumlah kolom nilai sama dengan kartu Nilai pemakaian ATK; nota batal tidak ikut.")
    st.download_button("Unduh CSV nota periode", laporan_owner.ekspor_csv(data),
                       f"pemakaian_atk_{data['awal']:%Y-%m}.csv", "text/csv",
                       disabled=not data['per_nota'])


def halaman_akun():
    st.title("Kelola Akun")
    try:
        akun = keamanan.daftar_akun(id_aktif())
    except PermissionError as exc:
        st.error(str(exc))
        return
    st.dataframe([{"Nama pengguna": a["nama_pengguna"],
                   "Nama": a["nama_lengkap"], "Peran": a["peran"],
                   "Aktif": bool(a["aktif"])} for a in akun], hide_index=True)

    st.subheader("Batas akses per peran")
    kepala, petugas_col, owner_col = st.columns(3)
    kepala.subheader("Peran Kepala")
    kepala.markdown("Memiliki semua akses Petugas. Kepala juga bisa "
                    "mengubah data barang, membatalkan nota, dan mengelola akun Petugas serta Owner.")
    petugas_col.subheader("Peran Petugas")
    petugas_col.markdown("Bisa melihat barang, riwayat, dan dasbor, mencatat nota, "
                        "serta mengganti sandi sendiri. Petugas tidak bisa membatalkan nota, "
                        "mengubah data barang, atau mengelola akun.")
    owner_col.subheader("Peran Owner")
    owner_col.markdown("Bisa melihat KPI dan daftar prioritas pembelian. "
                       "Owner tidak bisa mengubah data barang, transaksi, atau akun lain.")

    pilihan = st.selectbox("Peran akun baru", ["Petugas", "Owner"], key="peran_akun_baru")
    with st.form("form_akun_terkelola", clear_on_submit=True):
        st.caption(f"Peran: {pilihan}")
        nama = st.text_input("Nama pengguna")
        lengkap = st.text_input("Nama lengkap")
        sandi = st.text_input("Sandi awal", type="password")
        simpan = st.form_submit_button(f"Tambah {pilihan}")
    if simpan:
        try:
            keamanan.buat_akun_terkelola(id_aktif(), nama, lengkap, pilihan.lower(), sandi)
            selesai(f"Akun {pilihan} berhasil ditambahkan.")
        except (ValueError, PermissionError) as exc:
            st.error(str(exc))
    terkelola = {a["id_pengguna"]: a for a in akun if a["peran"] in keamanan.PERAN_TERKELOLA}
    if terkelola:
        target = st.selectbox("Pilih akun", list(terkelola),
                              format_func=lambda i: f"{terkelola[i]['nama_pengguna']} ({terkelola[i]['peran']})")
        aktif = bool(terkelola[target]["aktif"])
        if st.button("Nonaktifkan akun" if aktif else "Aktifkan akun"):
            try:
                keamanan.atur_akun_terkelola(id_aktif(), target, not aktif)
                selesai("Status akun diperbarui.")
            except (ValueError, PermissionError) as exc:
                st.error(str(exc))


if "pesan_sukses" in st.session_state:
    st.success(st.session_state.pop("pesan_sukses"))
gerbang_login()
pengguna = st.session_state["pengguna"]
st.sidebar.title("Menu ATK")
st.sidebar.write(f"Masuk sebagai **{pengguna['nama_lengkap']}** "
                 f"({pengguna['peran']})")
if st.sidebar.button("Keluar"):
    keluar()
peran = pengguna["peran"]
if peran == "owner":
    halaman = {"Dasbor Owner": halaman_dasbor_owner, "Ganti Sandi": halaman_ganti_sandi}
else:
    halaman = {"Beranda": beranda, "Data Barang": halaman_barang, "Catat Nota": halaman_catat,
               "Riwayat dan Rekap": halaman_riwayat, "Dasbor Periode": halaman_dasbor,
               "Ganti Sandi": halaman_ganti_sandi}
    if peran == "kepala":
        halaman["Kelola Akun"] = halaman_akun
menu = st.sidebar.radio("Halaman", list(halaman), key=f"halaman_{peran}")
halaman[menu]()
