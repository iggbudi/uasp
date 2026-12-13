"""Cetak angka yang dibandingkan dengan tampilan dasbor."""
import laporan


if __name__ == '__main__':
    awal, akhir = '2026-11-01', '2026-11-30'
    data = laporan.rekap_periode(awal, akhir)
    n, unit, nilai = laporan.indikator(data)
    print(f'{awal} sampai {akhir}')
    print(f'Nota keluar aktif: {n} | Unit penerima: {unit} | Nilai: Rp{nilai:,}'.replace(',', '.'))
    print(laporan.ekspor_rekap(data), end='')
