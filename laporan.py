"""Dataset tunggal untuk kartu, tabel, grafik dan CSV dasbor ATK."""
import csv
from datetime import date
import io

import database as db


def rekap_periode(dari, sampai):
    awal, akhir = date.fromisoformat(str(dari)), date.fromisoformat(str(sampai))
    if awal > akhir:
        raise ValueError('Tanggal awal tidak boleh melebihi tanggal akhir.')
    return [{'pihak': r['pihak'], 'jumlah_nota': r['jumlah_nota'],
             'total_nilai': r['total_nilai']}
            for r in db.rekap_unit_penerima(awal, akhir)]


def indikator(rows):
    return (sum(r['jumlah_nota'] for r in rows), len(rows),
            sum(r['total_nilai'] for r in rows))


def ekspor_rekap(rows):
    buffer = io.StringIO(newline='')
    writer = csv.writer(buffer)
    writer.writerow(['unit_penerima', 'jumlah_nota', 'total_nilai'])
    for r in rows:
        unit = r['pihak']
        # Teks masukan pengguna tidak boleh ditafsirkan sebagai formula spreadsheet.
        if unit.lstrip().startswith(('=', '+', '-', '@')):
            unit = "'" + unit
        writer.writerow([unit, r['jumlah_nota'], r['total_nilai']])
    return buffer.getvalue()
