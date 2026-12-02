# Data eksternal (kategori 2, 3, 4)

Berkas di folder ini dimuat ke database oleh `python etl/fetch_external.py csv`.
Unduh dari situs resmi, rapikan ke format di bawah, simpan sebagai `makro.csv` dan `harga_pangan.csv`.
Jangan mengarang angka: kolom `sumber` wajib menyebut asal data.

## makro.csv (kategori 2: biaya modal dan makro)
Kolom: `periode,indikator,nilai,sumber`

- `periode`: `YYYY-MM`
- `indikator`: `bi_rate`, `inflasi_yoy`, atau `bunga_kur`
- `nilai`: persen (contoh 5.25)
- `sumber`: contoh `bi.go.id Statistik BI-Rate`, `bps.go.id Tabel Inflasi`, `ekon.go.id`

Sumber yang disarankan:
- BI-Rate: https://www.bi.go.id/en/statistik/indikator atau https://www.bps.go.id/en/statistics-table/2/Mzc5IzI=/birate.html
- Inflasi: https://www.bps.go.id/en/statistics-table/2/MSMy/inflasi.html
- Bunga KUR: Kemenko Perekonomian (https://www.ekon.go.id), satu baris per periode berlakunya bunga

## harga_pangan.csv (kategori 3: harga bahan baku)
Kolom: `tanggal,komoditas,harga_rp_kg,sumber`

- `tanggal`: `YYYY-MM-DD`
- `komoditas`: contoh `beras`, `cabai_merah`, `bawang_merah`, `telur_ayam`, `daging_ayam`, `minyak_goreng`, `gula_pasir`
- `harga_rp_kg`: rupiah per kg (untuk minyak goreng boleh rupiah per liter; tulis di `sumber`)
- Sumber: PIHPS Nasional, https://www.bi.go.id/hargapangan (format unduhan perlu dicek, lalu dirapikan)

Pemetaan komoditas ke sektor (asumsi tim, dipakai pada uji tekan):
Kuliner / F&B = beras, cabai, bawang, telur, daging ayam, minyak goreng; Ritel & Perdagangan = gula, beras,
minyak goreng; Manufaktur Ringan dan Jasa & Kreatif = memakai inflasi umum sebagai pengganti.

## Kalender dan minat publik
Tidak perlu berkas manual. Diambil lewat API (`etl/fetch_external.py kalender` dan `minat`).
