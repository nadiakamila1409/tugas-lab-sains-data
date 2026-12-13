# Risiko Kredit UMKM per Sektor: Sistem Pendukung Keputusan (Tugas Besar)

Sistem untuk **analis kredit / pengelola pembiayaan mikro** yang memperbarui datanya sendiri setiap minggu,
mengecek mutu, mengevaluasi ulang model, dan menyajikan empat jenis analitik di satu dasbor.

**Perubahan dari Tugas-2.** Data lama (`data/raw/Dataset_Keuangan_UMKM_1200.csv`) tidak punya tanggal dan sumbernya
tidak jelas, sehingga tidak bisa diperbarui dan tidak bisa dipakai memprediksi bulan depan. Tugas Besar memakai
**data resmi bulanan** (OJK, Bank Indonesia, BPS) tentang kredit UMKM **per sektor**. Akibatnya keputusan bergeser dari
"UMKM mana" menjadi "sektor mana". Alasannya ditulis di `KENAPA-KAMI.md`. Dokumentasi Tugas-2 ada di `docs/README-TUGAS-2.md`.

## Keputusan dan jenis analitik

| # | Pertanyaan analis | Jenis | Bagian dasbor |
|---|---|---|---|
| 1 | Bagaimana posisi kredit dan NPL UMKM tiap sektor? | Deskriptif | 1 · Apa yang terjadi |
| 2 | Kenapa NPL sektor X tinggi atau naik? | Diagnostik | 2 · Mengapa |
| 3 | Dengan suku bunga/BI-Rate/inflasi bulan ini, berapa NPL tiap sektor bulan depan? | Prediktif | 3 · Bulan depan |
| 4 | Sektor mana yang diprioritaskan, dipantau, atau ditahan pembiayaannya? (diputuskan AI dari data sistem) | Preskriptif | 4 · Saran (AI) |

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

- `--tanpa-ambil` = tidak menarik data dari internet. Tanpa opsi ini skrip juga menarik inflasi (WebAPI BPS, butuh
  `KUNCI_API`) dan hari libur (Nager.Date).
- Saran AI butuh `KUNCI_AI` (kunci Gemini dari Google AI Studio). Tanpa kunci, saran dibuat dengan aturan cadangan dan
  dasbor menandainya dengan jelas.
- Mencoba tanpa data asli: `python etl/perbarui.py --data-uji` lalu `streamlit run dasbor/app.py -- --uji`.
  Data ini **palsu** dan semua keluarannya masuk `tests/keluaran_uji/` (tidak ikut di-commit). Dasbor menampilkan peringatan merah.
- Tes otomatis: `python -m pytest tests -q`.

Diuji dari nol oleh: [ISI: kelompok, tanggal, catatan di mana tersangkut].

## Pembaruan terjadwal

`.github/workflows/perbarui.yml` (di akar repo) menjalankan `python etl/perbarui.py` **setiap Senin 06.00 WIB**
(cron `0 23 * * 0` UTC) dan bisa dijalankan manual dari tab **Actions → perbarui-data → Run workflow**. Setiap kali jalan:

1. Menarik data otomatis (inflasi BPS, hari libur) lalu menggabungkannya ke `data/masuk/`.
2. **Cek mutu** (`etl/mutu_bulanan.py`). Ambang ada di `konfigurasi/param_ambang.csv`: baris ganda 0, sel kosong maks. 2%.
   Bila dilanggar, pemuatan **dihentikan**, `PERINGATAN` ditulis di log, dan job Actions ditandai gagal.
3. Membangun ulang `db/kredit_bulanan.db` (skema `schema/10_bulanan.sql`).
4. **Evaluasi ulang model** pada bulan baru: MAE model vs baseline ("NPL bulan depan = bulan ini") disimpan di
   `model/evaluasi-ulang.csv`. Bila model kalah dari baseline 2 kali berturut-turut, model **dilatih ulang** otomatis.
5. Menulis hasil analitik ke `hasil/` dan saran AI ke `hasil/saran_ai.json`.
6. Menambah satu baris ke `log/pembaruan.md`, lalu meng-commit `log/ model/ hasil/ data/masuk/`.

Secret yang dipakai (Settings → Secrets and variables → Actions): `KUNCI_API` (WebAPI BPS) dan `KUNCI_AI` (Gemini).
Catatan: jadwal Actions bisa terlambat saat GitHub sibuk, dan berhenti sendiri di repo publik setelah 60 hari tanpa aktivitas.

## Data

Lihat **`data/masuk/README.md`** untuk sumber, format, dan cara mengisi tiap berkas. Ringkasnya:

| Berkas | Isi | Sumber | Cara |
|---|---|---|---|
| `kredit_umkm.csv` | baki debet dan NPL kredit UMKM per sektor per bulan | OJK SPI / BI SEKI / SEKDA | manual bulanan |
| `suku_bunga_kredit.csv` | suku bunga kredit per sektor | OJK SPI / BI SEKI | manual bulanan |
| `makro.csv` | inflasi, BI-Rate, bunga KUR | BPS (otomatis), BI, Kemenko | otomatis + manual |
| `harga_pangan.csv` | harga pangan | PIHPS Nasional | manual |
| `kalender.csv` | hari libur | Nager.Date | otomatis |

## Model prediktif

`etl/model_npl.py`: regresi Ridge yang memprediksi **perubahan NPL bulan depan** per sektor dari kondisi bulan ini
(NPL, perubahan NPL, pertumbuhan kredit, suku bunga kredit, BI-Rate, inflasi, perubahan harga pangan, hari libur bulan
depan, dummy sektor). Fitur yang >20% kosong otomatis tidak dipakai. Model disimpan sebagai JSON (`model/model_npl.json`).
Uji awal (latih hanya dengan data sebelum bulan yang diuji) ada di `model/uji-mundur.csv`.

## Isi repo (bagian Tugas Besar)

```
etl/perbarui.py          satu perintah untuk seluruh siklus pembaruan
etl/ambil_otomatis.py    WebAPI BPS + Nager.Date -> data/masuk/
etl/mutu_bulanan.py      cek mutu (keras dan informasi)
etl/model_npl.py         model, evaluasi ulang, skenario, kontribusi faktor
etl/analitik.py          deskriptif dan diagnostik
etl/saran_ai.py          preskriptif: AI membaca angka sistem lalu memutuskan; dicek sebelum dipakai
dasbor/app.py            dasbor Streamlit (4 analitik + mutu data dan log)
konfigurasi/             ambang keputusan dan daftar tabel BPS
data/masuk/              data asli (lihat README di dalamnya)
log/pembaruan.md         log pembaruan (satu baris per pembaruan)
model/                   model dan evaluasi ulang
hasil/                   keluaran untuk dasbor dan memo
tests/                   tes dan pembuat DATA UJI PALSU
```

Berkas Tugas-2 (`etl/build_db.py`, `sql/q01..q08`, `schema/01_schema.sql`, `data/raw/`) tetap disimpan sebagai arsip.

## Batasan

- Data agregat per sektor: sistem tidak menilai UMKM satu per satu.
- Data OJK/BI terbit dengan jeda sekitar 1–2 bulan, jadi "bulan depan" berarti bulan setelah data terakhir yang terbit.
- Korelasi dan kontribusi faktor di bagian diagnostik bukan bukti sebab-akibat.
- Saran AI hanya boleh memakai angka dari sistem; jawabannya dicek otomatis dan dicatat sumbernya.
