# Sistem Penilaian Kelayakan dan Risiko Likuiditas UMKM

Sistem pendukung keputusan untuk **analis kredit atau pengelola pembiayaan mikro** di satu lembaga pembiayaan.

| # | Keputusan | Jenis analitik |
|---|---|---|
| 1 | UMKM mana yang layak dibiayai | Prediktif |
| 2 | UMKM mana yang perlu pendampingan dulu, dan pendampingan apa | Diagnostik |
| 3 | Berapa besar cicilan yang aman | Preskriptif |
| 4 | UMKM mana yang masuk daftar pantau saat biaya modal, harga bahan baku, atau musim berubah | Uji tekan |

**Status rilis:** Tugas-2 (database, ETL, 8 query, laporan mutu data). Tugas-3 (model, preskriptif, dasbor) dan Final (pembaruan otomatis, memo keputusan) menyusul.

## Empat kategori data

| # | Kategori | Sumber | Tabel | Cara masuk |
|---|---|---|---|---|
| 1 | Profil keuangan UMKM | `data/raw/Dataset_Keuangan_UMKM_1200.csv` | `umkm`, `dim_sektor` | `etl/build_db.py` |
| 2 | Biaya modal dan makro (BI-Rate, inflasi, bunga KUR) | BI, BPS, Kemenko Perekonomian | `ref_makro` | CSV manual lalu `etl/fetch_external.py csv` |
| 3 | Harga bahan baku | PIHPS Nasional (Bank Indonesia) | `ref_harga_pangan` | CSV manual lalu `etl/fetch_external.py csv` |
| 4 | Kalender dan minat publik | Nager.Date, Wikimedia Pageviews | `ref_kalender`, `ref_minat_publik` | `etl/fetch_external.py kalender` / `minat` |

Dataset UMKM tidak memiliki kolom tanggal. Kategori 2–4 tidak digabung per baris, tetapi menjadi skenario
uji tekan atas kategori 1 (keputusan 4). Lihat `laporan-mutu-data.md` untuk keterbatasan data.

**Sumber dataset UMKM:** [ISI: asal data, tanggal unduh, lisensi]. Belum terkonfirmasi, perlakukan sebagai data simulasi.

## Membangun database dari nol

Kebutuhan: Python 3.10+ dan pustaka pandas. SQLite sudah bawaan Python.

```bash
git clone https://github.com/<pemilik>/<nama-repo>.git
cd <nama-repo>
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt

python etl/build_db.py             # membuat db/umkm.db + memeriksa mutu data
python etl/jalankan_query.py       # menjalankan 8 query, hasil di sql/hasil/*.csv
```

Opsional, mengisi data eksternal (butuh internet; lihat `data/external/README.md`):

```bash
python etl/fetch_external.py kalender --tahun 2025 2026
python etl/fetch_external.py minat --artikel Lebaran Natal --mulai 2025-01-01 --selesai 2026-11-30
python etl/fetch_external.py csv
```
`build_db.py` selalu membuat ulang database dari nol (tabel eksternal ikut kosong), jadi jalankan `fetch_external.py` sesudahnya.

## Isi repo

```
schema/01_schema.sql      tabel dan batasan data
schema/02_views.sql       fitur turunan (margin, DSCR, rasio cicilan, kas bertahan) dan diagnosis
etl/build_db.py           membangun database + pemeriksaan mutu
etl/quality_checks.py     aturan cek mutu
etl/fetch_external.py     pengambil data eksternal
etl/jalankan_query.py     menjalankan query dan menyimpan hasil
sql/q01..q08_*.sql        8 query (4 deskriptif, 4 diagnostik)
sql/hasil/*.csv           hasil query
sql/HASIL-DAN-TAFSIRAN.md tafsiran tiap query
laporan-mutu-data.md      laporan mutu data
HARNESS.md                catatan harness (Antigravity)
AGENTS.md                 instruksi untuk agen AI
.agents/skills/           skill untuk Antigravity
```

## Definisi fitur (per bulan, juta rupiah)

- Laba usaha = pendapatan − HPP − biaya operasional
- Arus kas bersih = laba usaha − cicilan
- Margin = laba usaha ÷ pendapatan
- Rasio cicilan = cicilan ÷ pendapatan
- DSCR = laba usaha ÷ cicilan
- Bulan kas bertahan = saldo kas ÷ (HPP + biaya operasional + cicilan)

Ambang diagnosis ada di tabel `param_ambang` (DSCR < 1,25; margin < 15%; cicilan > 25% pendapatan; kas < 1 bulan biaya).

## Catatan penting

- Label `Status_Kesehatan` berasal dari dataset; aturan pelabelannya tidak diketahui (lihat Q07).
- Hasil analisis adalah latihan metode sampai sumber data terkonfirmasi.
- Jangan menaruh kunci API atau data pribadi di repo publik ini.
