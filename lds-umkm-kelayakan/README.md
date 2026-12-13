# Kredit UMKM per Sektor: Sistem Pendukung Keputusan Penyaluran (Tugas Besar)

Sistem untuk **analis kredit / pengelola pembiayaan UMKM** yang memperbarui datanya sendiri setiap minggu,
mengecek mutu, mengevaluasi ulang model, dan menyajikan empat jenis analitik di satu dasbor.

**Perubahan dari Tugas-2.** Data lama (`data/raw/Dataset_Keuangan_UMKM_1200.csv`) tidak punya tanggal dan sumbernya
tidak jelas, sehingga tidak bisa diperbarui dan tidak bisa dipakai memprediksi bulan depan. Tugas Besar memakai
**data resmi bulanan Bank Indonesia** (SEKI Tabel I.16 kredit UMKM per lapangan usaha, Juni 2016 sampai sekarang).
Tabel itu tidak memuat NPL, jadi yang diprediksi adalah **pertumbuhan kredit UMKM per sektor bulan depan**, dan
keputusan bergeser dari "UMKM mana" menjadi "sektor mana". Alasannya ditulis di `KENAPA-KAMI.md`.
Dokumentasi Tugas-2 ada di `docs/README-TUGAS-2.md`.

## Keputusan dan jenis analitik

| # | Pertanyaan analis | Jenis | Bagian dasbor |
|---|---|---|---|
| 1 | Berapa posisi, porsi, dan pertumbuhan kredit UMKM tiap sektor? | Deskriptif | 1 · Apa yang terjadi |
| 2 | Kenapa kredit sektor X melambat atau menyusut? | Diagnostik | 2 · Mengapa |
| 3 | Dengan suku bunga kredit, BI-Rate, dan inflasi bulan ini, berapa pertumbuhan kredit tiap sektor bulan depan? | Prediktif | 3 · Bulan depan |
| 4 | Sektor mana yang diprioritaskan, dipantau, atau ditahan penyalurannya? (diputuskan AI dari angka sistem) | Preskriptif | 4 · Saran (AI) |

## Menjalankan dari nol

Kebutuhan: Python 3.12 (3.10+ juga bisa) dan Git.

```bash
git clone https://github.com/nadiakamila1409/tugas-lab-sains-data.git
cd tugas-lab-sains-data/lds-umkm-kelayakan
python -m venv .venv
source .venv/bin/activate              # Windows: .venv\Scripts\activate
pip install -r requirements.txt

python etl/perbarui.py --tanpa-ambil   # bangun database dari data/masuk/, latih/evaluasi model, tulis hasil/
streamlit run dasbor/app.py            # buka http://localhost:8501
```

- `--tanpa-ambil` = tidak menarik data dari internet. Tanpa opsi ini skrip juga mengunduh tabel SEKI BI, inflasi
  (WebAPI BPS, butuh `KUNCI_API`), dan hari libur (Nager.Date).
- Kalau situs BI menolak unduhan otomatis: unduh `TABEL1_16.xls`, `TABEL1_26.xls`, `TABEL1_25_1.xls` dari
  bi.go.id/SEKI/tabel/ lewat browser, lalu `python etl/ambil_otomatis.py --dari-file TABEL1_16.xls TABEL1_26.xls TABEL1_25_1.xls`.
- Saran AI butuh `KUNCI_AI` (kunci Gemini dari Google AI Studio). Tanpa kunci, saran dibuat dengan aturan cadangan dan
  dasbor menandainya dengan jelas.
- Mencoba tanpa data asli: `python etl/perbarui.py --data-uji` lalu `streamlit run dasbor/app.py -- --uji`.
  Data ini **palsu** dan semua keluarannya masuk `tests/keluaran_uji/` (tidak ikut di-commit). Dasbor menampilkan peringatan merah.
- Tes otomatis: `python -m pytest tests -q`.

Diuji dari nol oleh: [ISI: kelompok, tanggal, catatan di mana tersangkut].

## Pembaruan terjadwal

`.github/workflows/perbarui.yml` (di akar repo) menjalankan `python etl/perbarui.py` **setiap Senin 06.00 WIB**
(cron `0 23 * * 0` UTC) dan bisa dijalankan manual dari tab **Actions → perbarui-data → Run workflow**. Setiap kali jalan:

1. Menarik data otomatis lalu menggabungkannya ke `data/masuk/`: tabel SEKI Bank Indonesia (I.16 kredit UMKM,
   I.26 suku bunga kredit, I.25.A BI-Rate), inflasi BPS, dan hari libur. Angka revisi BI menimpa angka lama.
2. **Cek mutu** (`etl/mutu_bulanan.py`). Ambang ada di `konfigurasi/param_ambang.csv`: baris ganda 0, sel kosong maks. 2%.
   Bila dilanggar, pemuatan **dihentikan**, `PERINGATAN` ditulis di log, dan job Actions ditandai gagal.
3. Membangun ulang `db/kredit_bulanan.db` (skema `schema/10_bulanan.sql`).
4. **Evaluasi ulang model** pada bulan baru: MAE model vs baseline (rata-rata pertumbuhan 3 bulan terakhir) disimpan di
   `model/evaluasi-ulang.csv`. Bila model kalah dari baseline 2 kali berturut-turut, model **dilatih ulang** otomatis.
5. Menulis hasil analitik ke `hasil/` dan saran AI ke `hasil/saran_ai.json`.
6. Menambah satu baris ke `log/pembaruan.md`, lalu meng-commit `log/ model/ hasil/ data/masuk/`.

Secret yang dipakai (Settings → Secrets and variables → Actions): `KUNCI_API` (WebAPI BPS) dan `KUNCI_AI` (Gemini).
Catatan: jadwal Actions bisa terlambat saat GitHub sibuk, dan berhenti sendiri di repo publik setelah 60 hari tanpa aktivitas.

## Data

Lihat **`data/masuk/README.md`** untuk sumber, format, dan cara mengisi tiap berkas. Ringkasnya:

| Berkas | Isi | Sumber | Cara |
|---|---|---|---|
| `kredit_umkm.csv` | baki debet kredit UMKM per sektor per bulan (17 sektor, Jun 2016 sampai sekarang) | BI SEKI I.16 | otomatis |
| `makro.csv` | suku bunga kredit modal kerja/investasi bank umum, BI-Rate, inflasi | BI SEKI I.26, I.25.A; BPS | otomatis |
| `kalender.csv` | hari libur | Nager.Date | otomatis |
| `harga_pangan.csv` | harga pangan (opsional) | PIHPS Nasional | manual |
| `suku_bunga_kredit.csv` | suku bunga per sektor (opsional, saat ini kosong) | - | manual |

## Model prediktif

`etl/model_kredit.py`: regresi Ridge yang memprediksi **pertumbuhan kredit UMKM bulan depan (%)** per sektor dari
kondisi bulan ini: pertumbuhan bulan ini dan rata-rata 3 bulan, pertumbuhan setahun, perubahan 3 bulan suku bunga
kredit modal kerja/investasi dan BI-Rate, inflasi, harga pangan, hari libur bulan depan, pola musiman (bulan
kalender), dan dummy sektor. Fitur yang >20% kosong otomatis tidak dipakai. Sektor dengan baki debet < Rp5 triliun
tidak diprediksi (terlalu fluktuatif). Model disimpan sebagai JSON (`model/model_kredit.json`).

- **Baseline:** pertumbuhan bulan depan = rata-rata pertumbuhan 3 bulan terakhir sektor itu.
- **Bulan putus:** Januari 2025 BI mengubah cakupan data (`konfigurasi/periode_putus.csv`). Perubahan Des 2024 ke
  Jan 2025 tidak dipakai sebagai pertumbuhan.
- **Uji awal** (latih hanya dengan data sebelum bulan yang diuji) ada di `model/uji-mundur.csv`.
- Catatan jujur: variabel suku bunga hanya sedikit mengubah akurasi. Skenario "biaya" di dasbor menunjukkan pola
  historis, bukan sebab-akibat.

## Isi repo (bagian Tugas Besar)

```
etl/perbarui.py          satu perintah untuk seluruh siklus pembaruan
etl/ambil_otomatis.py    BI SEKI + WebAPI BPS + Nager.Date -> data/masuk/
etl/bi_seki.py           pembaca tabel Excel SEKI Bank Indonesia
etl/mutu_bulanan.py      cek mutu (keras dan informasi)
etl/model_kredit.py      model, evaluasi ulang, skenario, kontribusi faktor
etl/analitik.py          deskriptif dan diagnostik
etl/saran_ai.py          preskriptif: AI membaca angka sistem lalu memutuskan; dicek sebelum dipakai
dasbor/app.py            dasbor Streamlit (4 analitik + mutu data dan log)
konfigurasi/             ambang keputusan, bulan putus, daftar tabel BPS
data/masuk/              data asli (lihat README di dalamnya)
log/pembaruan.md         log pembaruan (satu baris per pembaruan)
model/                   model dan evaluasi ulang
hasil/                   keluaran untuk dasbor dan memo
tests/                   tes dan pembuat DATA UJI PALSU
```

Berkas Tugas-2 (`etl/build_db.py`, `sql/q01..q08`, `schema/01_schema.sql`, `data/raw/`) tetap disimpan sebagai arsip.

## Batasan

- Data agregat nasional per sektor: sistem tidak menilai UMKM satu per satu.
- SEKI I.16 tidak memuat NPL, jadi risiko kredit (gagal bayar) tidak dianalisis; yang dianalisis arah penyaluran.
- Data BI terbit dengan jeda sekitar 1–2 bulan, jadi "bulan depan" berarti bulan setelah data terakhir yang terbit.
- Korelasi dan kontribusi faktor di bagian diagnostik bukan bukti sebab-akibat.
- Saran AI hanya boleh memakai angka dari sistem; jawabannya dicek otomatis dan dicatat sumbernya.
