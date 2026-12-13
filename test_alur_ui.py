"""Pengujian dari sudut pengguna: isi formulir, baca hasil yang tampak."""
from datetime import date
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

import database as db
from isi_contoh import isi, SANDI_LATIHAN

APP = Path(__file__).with_name('app.py')


@pytest.fixture
def simulasi(tmp_path, monkeypatch):
    monkeypatch.setattr(db, 'DB_PATH', tmp_path / 'uji.db')
    isi()
    return AppTest.from_file(str(APP), default_timeout=15).run()


def masuk(at, akun, sandi):
    at.text_input(key='login_nama').set_value(akun)
    at.text_input(key='login_sandi').set_value(sandi)
    next(b for b in at.button if b.label == 'Masuk').click().run()
    assert not at.exception


def menu(at, nama):
    next(r for r in at.sidebar.radio if r.label == 'Halaman').set_value(nama).run()
    assert not at.exception


def test_sandi_salah_tidak_membuka_area_kerja(simulasi):
    masuk(simulasi, 'petugas_demo', 'sandi-salah')
    assert simulasi.error
    assert not simulasi.sidebar.radio


def test_petugas_melihat_riwayat_tanpa_tombol_batal(simulasi):
    masuk(simulasi, 'petugas_demo', SANDI_LATIHAN)
    assert 'Kelola Akun' not in simulasi.sidebar.radio[0].options
    menu(simulasi, 'Riwayat dan Rekap')
    simulasi.text_input(key='flt_cari').set_value('NK-002').run()
    assert any('Hanya kepala' in info.value for info in simulasi.info)
    assert not any(b.label == 'Batalkan Nota' for b in simulasi.button)


def test_kelola_akun_menjelaskan_peran_dan_batas_akses(simulasi):
    masuk(simulasi, 'kepala_demo', SANDI_LATIHAN)
    menu(simulasi, 'Kelola Akun')
    assert {'Peran Kepala', 'Peran Petugas', 'Peran Owner'} <= {h.value for h in simulasi.subheader}
    assert any('Peran: Petugas' in c.value for c in simulasi.caption)
    assert any('tidak bisa membatalkan nota' in m.value for m in simulasi.markdown)

    for label, value in [('Nama pengguna', 'petugas_baru'),
                         ('Nama lengkap', 'Petugas Baru'),
                         ('Sandi awal', SANDI_LATIHAN)]:
        next(t for t in simulasi.text_input if t.label == label).set_value(value)
    next(b for b in simulasi.button if b.label == 'Tambah Petugas').click().run()
    assert not simulasi.exception
    akun = simulasi.dataframe[0].value.set_index('Nama pengguna')
    assert akun.loc['petugas_baru', 'Peran'] == 'petugas'


def test_kepala_membuat_owner_yang_melihat_kpi_tanpa_menu_operasional(simulasi):
    masuk(simulasi, 'kepala_demo', SANDI_LATIHAN)
    assert 'Dasbor Owner' not in simulasi.sidebar.radio[0].options
    menu(simulasi, 'Kelola Akun')
    next(s for s in simulasi.selectbox if s.label == 'Peran akun baru').set_value('Owner').run()
    for label, value in [('Nama pengguna', 'owner_demo'),
                         ('Nama lengkap', 'Owner Simulasi'),
                         ('Sandi awal', SANDI_LATIHAN)]:
        next(t for t in simulasi.text_input if t.label == label).set_value(value)
    next(b for b in simulasi.button if b.label == 'Tambah Owner').click().run()
    akun = simulasi.dataframe[0].value.set_index('Nama pengguna')
    assert akun.loc['owner_demo', 'Peran'] == 'owner'

    next(b for b in simulasi.sidebar.button if b.label == 'Keluar').click().run()
    masuk(simulasi, 'owner_demo', SANDI_LATIHAN)
    assert set(simulasi.sidebar.radio[0].options) == {'Dasbor Owner', 'Ganti Sandi'}
    assert {m.label for m in simulasi.metric} == {
        'Nilai pemakaian ATK', 'Jenis barang habis', 'Jenis barang di batas minimum',
        'Estimasi nilai stok saat ini',
    }
    assert any(h.value == 'Daftar prioritas pembelian' for h in simulasi.subheader)


def test_form_akun_pertama_menjelaskan_peran_kepala(tmp_path, monkeypatch):
    monkeypatch.setattr(db, 'DB_PATH', tmp_path / 'kosong.db')
    at = AppTest.from_file(str(APP), default_timeout=15).run()
    assert not at.exception
    assert any(c.value == 'Peran: Kepala (akun pertama)' for c in at.caption)


def test_dasbor_november_sesuai_nota_simulasi(simulasi):
    masuk(simulasi, 'kepala_demo', SANDI_LATIHAN)
    menu(simulasi, 'Dasbor Periode')
    aktual = {m.label: m.value for m in simulasi.metric}
    assert aktual == {'Nota keluar aktif': '2', 'Unit penerima': '2',
                      'Nilai pemakaian': 'Rp135.000'}


def test_periode_terbalik_memberi_pesan_tanpa_indikator(simulasi):
    masuk(simulasi, 'kepala_demo', SANDI_LATIHAN)
    menu(simulasi, 'Dasbor Periode')
    simulasi.date_input(key='dasbor_awal').set_value(date(2026, 12, 1)).run()
    assert any('Tanggal awal' in w.value for w in simulasi.warning)
    assert not simulasi.metric


def test_nota_berhasil_muncul_di_riwayat_setelah_buka_ulang(simulasi):
    masuk(simulasi, 'petugas_demo', SANDI_LATIHAN)
    menu(simulasi, 'Catat Nota')
    simulasi.text_input(key='nota_kode').set_value('NM-UJI')
    simulasi.date_input(key='nota_tanggal').set_value(date(2026, 11, 20))
    simulasi.text_input(key='nota_pihak').set_value('Pemasok Praktik')
    next(b for b in simulasi.button if b.label == 'Tambahkan ke Nota').click().run()
    next(b for b in simulasi.button if b.label == 'Simpan Nota').click().run()
    assert not simulasi.exception
    assert any('berhasil disimpan' in m.value for m in simulasi.success)
    baru = AppTest.from_file(str(APP), default_timeout=15).run()
    masuk(baru, 'petugas_demo', SANDI_LATIHAN)
    menu(baru, 'Riwayat dan Rekap')
    baru.text_input(key='flt_cari').set_value('NM-UJI').run()
    assert 'NM-UJI' in baru.dataframe[0].value['Kode'].tolist()
