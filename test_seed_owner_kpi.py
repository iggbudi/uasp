"""Jalankan skenario KPI pada salinan SQLite sementara."""
from contextlib import closing
from datetime import date
import sqlite3

import pytest

import database as db
import keamanan
import laporan_owner
from isi_contoh import SANDI_LATIHAN, isi


def test_seed_owner_mengisi_semua_kpi_tanpa_mengubah_data_lama(tmp_path, monkeypatch):
    from seed_owner_kpi import isi_skenario

    monkeypatch.setattr(db, 'DB_PATH', tmp_path / 'uji-kpi.db')
    isi()
    kepala = keamanan.periksa_login('kepala_demo', SANDI_LATIHAN)['id_pengguna']
    owner = keamanan.buat_akun_terkelola(kepala, 'owner_uji', 'Owner Uji', 'owner', SANDI_LATIHAN)
    nota_lama = {r['kode_nota']: r for r in db.daftar_nota()}
    barang_lama = db.daftar_barang()
    cadangan = tmp_path / 'sebelum.db'
    hari = date(2026, 12, 2)

    hasil = isi_skenario(hari, cadangan=cadangan)
    assert hasil['nota_baru'] == 5
    with closing(sqlite3.connect(cadangan.as_uri() + '?mode=ro', uri=True)) as conn:
        assert conn.execute('SELECT COUNT(*) FROM nota').fetchone()[0] == len(nota_lama)
    assert {r['kode_nota']: r for r in db.daftar_nota() if r['kode_nota'] in nota_lama} == nota_lama
    barang = {r['id_barang']: r for r in db.daftar_barang()}
    assert [barang[r['id_barang']] for r in barang_lama] == barang_lama
    assert not db.periksa_selisih_stok()

    kpi = laporan_owner.data_dasbor(owner, hari, hari_ini=hari)
    assert kpi['nilai_pemakaian'] > 0 and kpi['nilai_pembanding'] > 0
    assert kpi['nilai_stok'] > 0
    assert kpi['stok_habis'] == 2
    assert kpi['stok_minimum'] == 2
    assert [r['stok'] for r in kpi['prioritas'] if r['status'] == 'Habis'] == [0, 0]
    assert sorted(r['stok'] for r in kpi['prioritas'] if r['status'] != 'Habis') == [5, 10]
    assert len(kpi['tren']) >= 2 and len(kpi['per_unit']) >= 2 and len(kpi['per_barang']) >= 4

    with pytest.raises(ValueError, match='sudah ada'):
        isi_skenario(hari, cadangan=tmp_path / 'tidak-dibuat.db')
    assert len(db.daftar_nota()) == len(nota_lama) + 5
    assert not (tmp_path / 'tidak-dibuat.db').exists()
