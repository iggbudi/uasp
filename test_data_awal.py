"""Inisialisasi otomatis data simulasi untuk aplikasi demo live."""
from contextlib import closing
from datetime import date
from pathlib import Path
import sqlite3

import streamlit as st
from streamlit.testing.v1 import AppTest

import data_awal
import database as db
import keamanan
from isi_contoh import SANDI_LATIHAN

APP = Path(__file__).with_name('app.py')
HARI = date(2026, 12, 13)


def test_saklar_hanya_aktif_dengan_nilai_1(monkeypatch):
    monkeypatch.delenv(data_awal.SAKLAR, raising=False)
    assert not data_awal.diaktifkan()
    monkeypatch.setenv(data_awal.SAKLAR, '0')
    assert not data_awal.diaktifkan()
    monkeypatch.setenv(data_awal.SAKLAR, '1')
    assert data_awal.diaktifkan()


def test_database_baru_berisi_data_multi_periode_dan_tiga_akun(tmp_path, monkeypatch):
    monkeypatch.setattr(db, 'DB_PATH', tmp_path / 'atk.db')
    ringkas = data_awal.siapkan_jika_belum_ada(HARI)
    assert ringkas == {'nota': 209, 'dibatalkan': 9, 'bulan': 4, 'akun': 3}
    assert db.DB_PATH == tmp_path / 'atk.db'
    assert [p.name for p in tmp_path.iterdir()] == ['atk.db']
    for akun, peran in (('petugas_demo', 'petugas'), ('kepala_demo', 'kepala'), ('owner_demo', 'owner')):
        assert keamanan.periksa_login(akun, SANDI_LATIHAN)['peran'] == peran


def test_database_yang_sudah_ada_tidak_disentuh(tmp_path, monkeypatch):
    monkeypatch.setattr(db, 'DB_PATH', tmp_path / 'atk.db')
    db.init_db()
    sebelum = db.DB_PATH.read_bytes()
    assert data_awal.siapkan_jika_belum_ada(HARI) is None
    assert db.DB_PATH.read_bytes() == sebelum
    assert not keamanan.ada_pengguna()


def test_aplikasi_dengan_saklar_langsung_membuka_login_dan_dasbor_owner(tmp_path, monkeypatch):
    monkeypatch.setattr(db, 'DB_PATH', tmp_path / 'atk.db')
    monkeypatch.setenv(data_awal.SAKLAR, '1')
    st.cache_resource.clear()
    try:
        at = AppTest.from_file(str(APP), default_timeout=60).run()
        assert not at.exception
        assert any(t.value == 'Masuk ke Aplikasi ATK' for t in at.title)
        at.text_input(key='login_nama').set_value('owner_demo')
        at.text_input(key='login_sandi').set_value(SANDI_LATIHAN)
        next(b for b in at.button if b.label == 'Masuk').click().run()
        assert not at.exception
        assert any(t.value == 'Dasbor Owner' for t in at.title)
        assert len(at.metric) == 4
    finally:
        st.cache_resource.clear()
    with closing(sqlite3.connect(tmp_path / 'atk.db')) as conn:
        assert conn.execute("SELECT COUNT(DISTINCT substr(tanggal, 1, 7)) FROM nota").fetchone()[0] >= 3
