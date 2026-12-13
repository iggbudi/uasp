"""Uji peran Owner, migrasi, dan indikator dengan SQLite sementara."""
from contextlib import closing
from datetime import date
import sqlite3

import pytest

import database as db
import keamanan
from isi_contoh import isi, SANDI_LATIHAN


@pytest.fixture
def akun_latihan(tmp_path, monkeypatch):
    monkeypatch.setattr(db, 'DB_PATH', tmp_path / 'owner-uji.db')
    isi()
    kepala = keamanan.periksa_login('kepala_demo', SANDI_LATIHAN)['id_pengguna']
    petugas = keamanan.periksa_login('petugas_demo', SANDI_LATIHAN)['id_pengguna']
    return kepala, petugas


def test_kepala_membuat_owner_tanpa_membuka_akses_tulis(akun_latihan):
    kepala, petugas = akun_latihan
    with pytest.raises(PermissionError):
        keamanan.buat_akun_terkelola(petugas, 'pemilik', 'Pemilik Simulasi', 'owner', SANDI_LATIHAN)
    owner = keamanan.buat_akun_terkelola(kepala, 'pemilik', 'Pemilik Simulasi', 'owner', SANDI_LATIHAN)
    assert keamanan.periksa_login('pemilik', SANDI_LATIHAN)['peran'] == 'owner'
    with pytest.raises(ValueError):
        keamanan.buat_akun_terkelola(kepala, 'kepala2', 'Kepala Kedua', 'kepala', SANDI_LATIHAN)
    barang = db.daftar_barang()[0]
    nota = next(r for r in db.daftar_nota() if r['jenis'] == 'keluar' and r['status'] == 'aktif')
    with pytest.raises(PermissionError):
        db.simpan_nota('OWNER-UJI', 'masuk', '2026-11-12', 'Simulasi', [(barang['id_barang'], 1)], pelaku=owner)
    with pytest.raises(PermissionError):
        db.ubah_harga(barang['id_barang'], 500, pelaku=owner)
    with pytest.raises(PermissionError):
        db.batalkan_nota(nota['id_nota'], 'Simulasi', pelaku=owner)
    with pytest.raises(PermissionError):
        keamanan.daftar_akun(owner)
    keamanan.atur_akun_terkelola(kepala, owner, False)
    with pytest.raises(ValueError):
        keamanan.periksa_login('pemilik', SANDI_LATIHAN)


def test_migrasi_peran_preservasi_login_dan_fk(tmp_path, monkeypatch):
    legacy = tmp_path / 'lama.db'
    monkeypatch.setattr(db, 'DB_PATH', legacy)
    with closing(sqlite3.connect(legacy)) as conn:
        conn.executescript('''
            CREATE TABLE pengguna (
                id_pengguna INTEGER PRIMARY KEY,
                nama_pengguna TEXT NOT NULL COLLATE NOCASE UNIQUE,
                nama_lengkap TEXT NOT NULL,
                peran TEXT NOT NULL CHECK (peran IN ('petugas','kepala')),
                garam TEXT NOT NULL, hash_sandi TEXT NOT NULL,
                aktif INTEGER NOT NULL DEFAULT 1 CHECK (aktif IN (0,1))
            );
            CREATE TABLE nota (
                id_nota INTEGER PRIMARY KEY, kode_nota TEXT NOT NULL UNIQUE,
                dibuat_oleh INTEGER REFERENCES pengguna(id_pengguna) ON DELETE RESTRICT,
                dibatalkan_oleh INTEGER REFERENCES pengguna(id_pengguna) ON DELETE RESTRICT
            );
        ''')
    kepala = keamanan.buat_akun_pertama('lama', 'Kepala Lama', SANDI_LATIHAN)
    with db.koneksi() as conn:
        conn.execute('INSERT INTO nota VALUES (9, ?, ?, ?)', ('NOTA-LAMA', kepala, kepala))
    db.init_db()
    db.init_db()  # Migrasi idempoten.
    assert keamanan.periksa_login('lama', SANDI_LATIHAN)['id_pengguna'] == kepala
    with db.koneksi() as conn:
        assert tuple(conn.execute(
            'SELECT id_nota, kode_nota, dibuat_oleh, dibatalkan_oleh, dibatalkan_pada FROM nota'
        ).fetchone()) == (9, 'NOTA-LAMA', kepala, kepala, None)
        assert {row['table'] for row in conn.execute('PRAGMA foreign_key_list(nota)')} == {'pengguna'}
        assert not conn.execute('PRAGMA foreign_key_check').fetchall()
        # Owner adalah nilai sah setelah migrasi tabel lama.
        conn.execute('UPDATE pengguna SET peran = ? WHERE id_pengguna = ?', ('owner', kepala))
    assert keamanan.periksa_login('lama', SANDI_LATIHAN)['peran'] == 'owner'


def test_kpi_pemakaian_historis_hanya_untuk_owner_aktif(akun_latihan):
    import laporan_owner as laporan

    kepala, _ = akun_latihan
    owner = keamanan.buat_akun_terkelola(kepala, 'pemilik', 'Pemilik', 'owner', SANDI_LATIHAN)
    with pytest.raises(PermissionError):
        laporan.data_dasbor(kepala, date(2026, 11, 1), hari_ini=date(2026, 12, 1))
    with pytest.raises(PermissionError):
        laporan.pilihan_bulan(kepala, hari_ini=date(2026, 12, 1))
    barang = db.daftar_barang()[0]
    db.ubah_harga(barang['id_barang'], 90_000, pelaku=kepala)
    hasil = laporan.data_dasbor(owner, date(2026, 11, 20), hari_ini=date(2026, 12, 1))
    assert hasil['nilai_pemakaian'] == 135_000
    assert hasil['nilai_pembanding'] is None
    assert hasil['jumlah_nota'] == hasil['jumlah_unit'] == 2
    assert sum(r['nilai'] for r in hasil['per_unit']) == 135_000
    assert sum(r['nilai'] for r in hasil['per_barang']) == 135_000
    assert hasil['tren'][-1] == {'bulan': '2026-11', 'nilai': 135_000}
    assert hasil['nilai_stok'] == 785_000
    keamanan.atur_akun_terkelola(kepala, owner, False)
    with pytest.raises(PermissionError):
        laporan.data_dasbor(owner, date(2026, 11, 1), hari_ini=date(2026, 12, 1))


def test_bulan_berjalan_dibandingkan_dengan_hari_yang_sepadan(akun_latihan):
    import laporan_owner as laporan

    kepala, petugas = akun_latihan
    owner = keamanan.buat_akun_terkelola(kepala, 'pemilik', 'Pemilik', 'owner', SANDI_LATIHAN)
    pulpen = db.daftar_barang()[1]['id_barang']
    db.simpan_nota('DES-03', 'keluar', '2026-12-03', 'Unit A', [(pulpen, 2)], pelaku=petugas)
    db.simpan_nota('NOV-20', 'keluar', '2026-11-20', 'Unit A', [(pulpen, 2)], pelaku=petugas)
    db.simpan_nota('DES-20', 'keluar', '2026-12-20', 'Unit A', [(pulpen, 2)], pelaku=petugas)
    hari_ini = date(2026, 12, 15)
    hasil = laporan.data_dasbor(owner, date(2026, 12, 1), hari_ini=hari_ini)
    assert laporan.pilihan_bulan(owner, hari_ini=hari_ini) == [date(2026, 12, 1), date(2026, 11, 1)]
    assert hasil['akhir'] == hari_ini
    assert hasil['pembanding_akhir'] == date(2026, 11, 15)
    assert hasil['nilai_pemakaian'] == 10_000
    assert hasil['nilai_pembanding'] == 135_000


def test_stok_habis_dan_batas_minimum_dihitung_terpisah(akun_latihan):
    import laporan_owner as laporan

    kepala, petugas = akun_latihan
    owner = keamanan.buat_akun_terkelola(kepala, 'pemilik', 'Pemilik', 'owner', SANDI_LATIHAN)
    kertas, pulpen = db.daftar_barang()
    db.simpan_nota('HABIS', 'keluar', '2026-11-22', 'Unit A',
                  [(kertas['id_barang'], kertas['stok'])], pelaku=petugas)
    with db.koneksi() as conn:
        conn.execute('UPDATE barang SET stok_minimum=stok WHERE id_barang=?', (pulpen['id_barang'],))
    hasil = laporan.data_dasbor(owner, date(2026, 11, 1), hari_ini=date(2026, 12, 1))
    assert (hasil['stok_habis'], hasil['stok_minimum'], hasil['nilai_stok']) == (1, 1, 65_000)
    assert [r['kode_barang'] for r in hasil['prioritas']] == [kertas['kode_barang'], pulpen['kode_barang']]


def test_csv_owner_sama_dengan_kpi_dan_tanpa_nota_batal(akun_latihan):
    import csv
    import io
    import laporan_owner as laporan

    kepala, _ = akun_latihan
    owner = keamanan.buat_akun_terkelola(kepala, 'pemilik', 'Pemilik', 'owner', SANDI_LATIHAN)
    data = laporan.data_dasbor(owner, date(2026, 11, 1), hari_ini=date(2026, 12, 1))
    baris = list(csv.DictReader(io.StringIO(laporan.ekspor_csv(data))))
    assert sum(int(r['nilai']) for r in baris) == data['nilai_pemakaian']
    assert len(baris) == data['jumlah_nota']
    per_unit = {}
    for r in baris:
        per_unit[r['unit_penerima']] = per_unit.get(r['unit_penerima'], 0) + int(r['nilai'])
    assert per_unit == {r['unit']: r['nilai'] for r in data['per_unit']}
    assert 'NK-003' not in {r['kode_nota'] for r in baris}  # nota batal di isi_contoh
