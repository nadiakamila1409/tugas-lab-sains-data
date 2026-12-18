# Catatan Model dan Evaluasi — Analisis Kredit UMKM (BI SEKI Tabel I.16)

Dokumen ini merangkum pendekatan analitik, metode evaluasi, dan keterbatasan data yang digunakan pada proyek `lds-umkm-kelayakan` (dashboard `app.py` dan `fitur_dasbor_bi.py`).

## 1. Pendekatan Analitik

### A. Deskriptif (*Tab: Apa yang terjadi*)
- **Tujuan:** Menyajikan kondisi historis dan tren kredit UMKM per sektor ekonomi.
- **Sumber Data:** Bank Indonesia — SEKI Tabel I.16 (data bulanan sejak Juni 2016).
- **Metode & Keluaran:**
  - Agregasi baki debet (posisi kredit) per sektor dan total UMKM.
  - Perhitungan pertumbuhan tahunan (*Year-on-Year* / YoY) dan bulanan (*Month-on-Month* / MoM).
  - Visualisasi perbandingan hingga maksimal 8 sektor sekaligus dengan filter rentang waktu (1 tahun terakhir, 3 tahun terakhir, sejak Juni 2016, atau kustom).

### B. Diagnostik (*Tab: Mengapa*)
- **Tujuan:** Mengidentifikasi sektor dan periode yang mendorong kenaikan atau perlambatan pertumbuhan kredit.
- **Metode & Keluaran:**
  - Dekomposisi kontribusi pertumbuhan per sektor terhadap total perubahan kredit UMKM.
  - Perbandingan laju pertumbuhan antarsektor untuk mendeteksi anomali, lonjakan, atau kontraksi musiman.
  - Analisis korelasi sederhana atau pergeseran pangsa (*share*) tiap sektor dari waktu ke waktu.

### C. Prediktif (*Tab: Bulan depan*)
- **Tujuan:** Memberikan proyeksi jangka pendek pertumbuhan atau posisi kredit UMKM pada periode berikutnya.
- **Metode & Keluaran:**
  - Pemodelan deret waktu (*time series*) pada data historis bulanan per sektor untuk memperkirakan nilai/pertumbuhan bulan depan.
  - Pembaruan evaluasi model dijalankan ulang secara berkala mengikuti pembaruan data otomatis (`etl/` dan `model/`).
  - Hasil proyeksi ditampilkan sebagai estimasi tren beserta perbandingan terhadap nilai historis aktual.

### D. Preskriptif (*Tab: Saran (AI)* — `etl/saran_ai.py`)
- **Tujuan:** Menerjemahkan temuan deskriptif, diagnostik, dan prediktif menjadi rekomendasi tindakan yang ringkas dan mudah dipahami.
- **Metode:** Aturan/logika berbasis konteks hasil agregasi dan prediksi (serta ringkasan otomatis melalui modul `saran_ai.py`) untuk menyoroti sektor prioritas, risiko perlambatan, dan fokus pemantauan berikutnya.

---

## 2. Metrik Evaluasi

Evaluasi model prediktif dilakukan menggunakan metrik kesalahan (*error*) pada data uji historis (pendekatan *out-of-sample* / *backtesting*):

| Metrik | Kegunaan | Interpretasi |
| :--- | :--- | :--- |
| **MAE** (*Mean Absolute Error*) | Mengukur rata-rata selisih absolut antara nilai aktual dan prediksi. | Semakin kecil nilainya, semakin akurat prediksi dalam satuan asli data. |
| **RMSE** (*Root Mean Squared Error*) | Memberi bobot lebih besar pada kesalahan prediksi yang ekstrem. | Membantu mendeteksi apakah model sering meleset jauh pada periode tertentu. |
| **MAPE** (*Mean Absolute Percentage Error*) | Mengukur kesalahan relatif dalam bentuk persentase. | Memudahkan perbandingan akurasi antarsektor dengan skala baki debet berbeda. |

> **Catatan:** Untuk pemantauan berkelanjutan, hasil evaluasi dicatat setiap kali proses pembaruan data dan pelatihan ulang dijalankan (lihat folder `hasil/` dan `log/`).

---

## 3. Keterbatasan Data dan Asumsi

1. **Cakupan Data Agregat:** Data BI SEKI Tabel I.16 bersifat agregat per sektor ekonomi, sehingga tidak merepresentasikan kondisi arus kas atau rasio keuangan usaha mikro/kecil secara individual.
2. **Jeda Publikasi & Revisi Data:** Data bulanan Bank Indonesia memiliki jeda waktu rilis (*reporting lag*) dan berpotensi mengalami revisi historis pada publikasi berikutnya.
3. **Dampak Guncangan Eksternal:** Perubahan makroekonomi, kebijakan suku bunga, atau kejadian luar biasa (seperti periode pandemi) dapat menyebabkan pola historis tidak sepenuhnya mencerminkan kondisi masa depan.
4. **Horizon Proyeksi Pendek:** Model dioptimalkan untuk proyeksi jangka pendek (*bulan depan*); tingkat ketidakpastian akan meningkat jika digunakan untuk proyeksi jangka panjang.
5. **Kualitas Data & Ekspektasi Input:** Perubahan struktur kolom atau format berkas sumber di `data/raw/` atau `data/masuk/` dapat memengaruhi alur ETL. Status kelengkapan dan anomali data dipantau melalui tab **Mutu data & log**.
6. **Saran AI Bersifat Pendukung:** Rekomendasi pada tab **Saran (AI)** ditujukan sebagai alat bantu analisis awal, bukan keputusan kredit final.

---

## 4. Tautan Terkait
- Ringkasan proyek & panduan tugas: `docs/README-TUGAS-2.md`
- Rencana pengembangan: `docs/rencana-antigravity.md`
- Implementasi saran AI: `etl/saran_ai.py`
- Antarmuka dashboard: `dasbor/fitur_dasbor_bi.py` / `app.py`
