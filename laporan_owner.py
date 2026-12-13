"""Dasbor keputusan Owner. Pemakaian historis dan persediaan terkini dipisah."""
from calendar import monthrange
import csv
from datetime import date
import io

import database as db

BULAN = ('Januari', 'Februari', 'Maret', 'April', 'Mei', 'Juni',
         'Juli', 'Agustus', 'September', 'Oktober', 'November', 'Desember')
PEMAKAIAN = """
    FROM nota n JOIN rincian_nota r ON r.id_nota = n.id_nota
"""
FILTER = "WHERE n.jenis = 'keluar' AND n.status = 'aktif' AND n.tanggal BETWEEN ? AND ?"
NILAI = 'SUM(r.jumlah * r.harga_saat_transaksi)'


def label_bulan(bulan):
    return f'{BULAN[bulan.month-1]} {bulan.year}'


def _geser(bulan, selisih):
    tahun, index = divmod(bulan.year * 12 + bulan.month - 1 + selisih, 12)
    return date(tahun, index+1, 1)


def _akhir(bulan):
    return bulan.replace(day=monthrange(bulan.year, bulan.month)[1])


def _bulan_pertama(conn, batas):
    pertama = conn.execute("""
        SELECT MIN(tanggal) FROM nota
        WHERE jenis='keluar' AND status='aktif' AND tanggal <= ?
    """, (batas.isoformat(),)).fetchone()[0]
    return date.fromisoformat(pertama).replace(day=1) if pertama else None


def pilihan_bulan(pelaku, *, hari_ini=None):
    hari_ini = hari_ini or date.today()
    bulan = hari_ini.replace(day=1)
    with db.koneksi() as conn:
        conn.execute('PRAGMA query_only = ON')
        db.wajib_peran(conn, pelaku, 'owner')
        pertama = _bulan_pertama(conn, hari_ini) or bulan
    opsi = []
    while bulan >= pertama:
        opsi.append(bulan)
        if bulan == pertama:
            break
        bulan = _geser(bulan, -1)
    return opsi


def _tren_bulanan(conn, awal_laporan, akhir_laporan):
    pertama = _bulan_pertama(conn, akhir_laporan) or awal_laporan
    mulai = max(pertama, _geser(awal_laporan, -5))
    data = {r['bulan']: r['nilai'] for r in conn.execute(f'''
        SELECT substr(n.tanggal,1,7) AS bulan, {NILAI} AS nilai
        {PEMAKAIAN} {FILTER} GROUP BY bulan
    ''', (mulai.isoformat(), akhir_laporan.isoformat()))}
    tren = []
    while mulai <= awal_laporan:
        kunci = mulai.isoformat()[:7]
        tren.append({'bulan': kunci, 'nilai': data.get(kunci, 0)})
        mulai = _geser(mulai, 1)
    return tren


def data_dasbor(pelaku, bulan, *, hari_ini=None):
    hari_ini = hari_ini or date.today()
    awal = bulan.replace(day=1)
    with db.koneksi() as conn:
        conn.execute('PRAGMA query_only = ON')
        conn.execute('BEGIN')  # Baca indikator dan rincian dari snapshot yang sama.
        db.wajib_peran(conn, pelaku, 'owner')
        if awal > hari_ini:
            raise ValueError('Bulan laporan tidak boleh di masa depan.')
        akhir_kalender = _akhir(awal)
        akhir = min(akhir_kalender, hari_ini)
        periode = (awal.isoformat(), akhir.isoformat())
        pembanding_awal = _geser(awal, -1)
        pembanding_akhir = _akhir(pembanding_awal)
        if akhir < akhir_kalender:
            pembanding_akhir = (pembanding_awal.replace(day=akhir.day)
                                if akhir.day <= pembanding_akhir.day else None)
        pembanding = None
        if pembanding_akhir is not None:
            pembanding = conn.execute(f'SELECT {NILAI} {PEMAKAIAN} {FILTER}',
                                      (pembanding_awal.isoformat(), pembanding_akhir.isoformat())).fetchone()[0]

        per_unit = [dict(r) for r in conn.execute(f'''
            SELECT n.pihak AS unit, COUNT(DISTINCT n.id_nota) AS nota, {NILAI} AS nilai
            {PEMAKAIAN} {FILTER} GROUP BY n.pihak ORDER BY nilai DESC, unit
        ''', periode)]
        per_barang = [dict(r) for r in conn.execute(f'''
            SELECT b.kode_barang, b.nama_barang, {NILAI} AS nilai
            {PEMAKAIAN} JOIN barang b ON b.id_barang = r.id_barang
            {FILTER} GROUP BY b.id_barang ORDER BY nilai DESC, b.kode_barang
        ''', periode)]
        per_nota = [dict(r) for r in conn.execute(f'''
            SELECT n.kode_nota, n.tanggal, n.pihak AS unit,
                   COUNT(r.id_rincian) AS baris, {NILAI} AS nilai
            {PEMAKAIAN} {FILTER} GROUP BY n.id_nota ORDER BY n.tanggal, n.kode_nota
        ''', periode)]
        stok = conn.execute('''
            SELECT COALESCE(SUM(stok=0), 0) AS stok_habis,
                   COALESCE(SUM(stok>0 AND stok<=stok_minimum), 0) AS stok_minimum,
                   COALESCE(SUM(stok*harga), 0) AS nilai_stok
            FROM barang WHERE aktif=1
        ''').fetchone()
        prioritas = [dict(r) for r in conn.execute('''
            SELECT kode_barang, nama_barang, stok, stok_minimum, satuan,
                   CASE WHEN stok=0 THEN 'Habis' ELSE 'Di batas minimum' END AS status
            FROM barang WHERE aktif=1 AND stok<=stok_minimum
            ORDER BY (stok=0) DESC, nama_barang, kode_barang
        ''')]
        return dict(stok) | {
            'awal': awal, 'akhir': akhir, 'parsial': akhir < akhir_kalender,
            'pembanding_awal': pembanding_awal, 'pembanding_akhir': pembanding_akhir,
            'nilai_pembanding': pembanding, 'nilai_pemakaian': sum(r['nilai'] for r in per_unit),
            'jumlah_nota': sum(r['nota'] for r in per_unit), 'jumlah_unit': len(per_unit),
            'per_unit': per_unit, 'per_barang': per_barang, 'per_nota': per_nota,
            'prioritas': prioritas,
            'tren': _tren_bulanan(conn, awal, akhir),
        }


def ekspor_csv(data):
    """CSV nota keluar aktif pada periode terpilih, dari snapshot yang sama dengan kartu KPI.

    Jumlah kolom nilai = kartu Nilai pemakaian ATK; banyaknya baris = jumlah nota.
    """
    buf = io.StringIO()
    tulis = csv.writer(buf, lineterminator='\n')
    tulis.writerow(['kode_nota', 'tanggal', 'unit_penerima', 'jumlah_baris', 'nilai'])
    for r in data['per_nota']:
        tulis.writerow([r['kode_nota'], r['tanggal'], r['unit'], r['baris'], r['nilai']])
    return buf.getvalue()
