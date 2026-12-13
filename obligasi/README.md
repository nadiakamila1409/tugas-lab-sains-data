# 📊 Indonesia Macro-Financial Intelligence & Bond Yield Decision Dashboard

Aplikasi web interaktif berbasis analitik 4-tingkat (*Descriptive, Diagnostic, Predictive,* dan *Prescriptive*) yang memetakan hubungan antara kebijakan suku bunga acuan **Bank Indonesia (BI-7Day-RR)** dan **Imbal Hasil (*Yield*) Obligasi Pemerintah Indonesia Tenor 10 Tahun** selama 10 tahun (Desember 2016 – Desember 2026 / 121 bulan).

Dashboard ini dirancang sebagai *Decision Support System* (DSS) bagi **CFO Perusahaan**, **Manajer Investasi**, maupun **Analis Kebijakan** untuk mengukur biaya pendanaan (*cost of fund*), mendeteksi anomali pasar, memproyeksikan beban bunga hingga 3 tahun ke depan, serta menghasilkan rekomendasi strategis berbasis AI.

---

## 🎯 Fitur Utama (4 Pilar Analitik)

### 1. Descriptive Analytics (Gambaran Historis)
* **Ringkasan KPI 10 Tahun:** Menampilkan posisi terkini (*Yield* 7,89%, *BI Rate* 6,00%, *Spread* 1,89%) beserta titik tertinggi, terendah, dan rata-rata historis (2016–2026).
* **Visualisasi Multi-Dimensi:** Grafik garis ganda (*dual-line chart*) tren bulanan BI Rate vs. Yield Obligasi 10 Tahun dan grafik batang perbandingan rata-rata tahunan (*YoY*).

### 2. Diagnostic Analytics (*Root-Cause & Anomaly Detection*)
* **Uji Korelasi Kebijakan Moneter:** Mengukur seberapa kuat transmisi perubahan suku bunga BI terhadap pergerakan *yield* jangka panjang dan penyempitan/pelebaran *spread* (korelasi BI Rate vs. Spread sebesar `-0,82`).
* **Drill-Down Bulanan:** Analisis otomatis penyebab kenaikan atau penurunan *yield* pada bulan tertentu dibandingkan bulan sebelumnya (*MoM*) dan rata-rata historis.
* **Deteksi Lonjakan Ekstrem:** Mengidentifikasi 5 periode lonjakan *yield* paling signifikan dalam satu dekade beserta konteks pemicunya.

### 3. Predictive Analytics (Proyeksi 3 Tahun & Simulasi Biaya)
* **Forecasting 36 Bulan (2027–2029):** Menggunakan model regresi *Ordinary Least Squares (OLS)* dengan faktor peluruhan residual (*residual decay*) berdasarkan 121 titik data historis.
* **Simulasi Skenario Biaya (*What-If Analysis*):** Pengguna dapat mengatur **Nominal Pembiayaan/Investasi (Rp Miliar)**, **Target Skenario BI Rate**, serta **Biaya Emisi/Admin (%)** untuk menghitung estimasi beban bunga bulanan dan total biaya kumulatif selama 3 tahun ke depan.

### 4. Prescriptive Analytics (AI Decision Engine)
* **Integrasi Gemini AI:** Mengirimkan ringkasan statistik 10 tahun, posisi pasar terkini, dan hasil simulasi biaya ke model Gemini untuk menghasilkan rekomendasi keputusan operasional sesuai peran pengguna (*CFO, Investor,* atau *Analis*).
* **Offline Rule-Based Fallback:** Dilengkapi mesin analitik lokal berbasis aturan sehingga dashboard tetap dapat memberikan keputusan terstruktur meskipun dijalankan secara *offline* tanpa koneksi internet atau API Key.

---

## 🔄 Fitur Manajemen Data (*Dynamic ETL*)
Dashboard mendukung pembaruan dataset secara mandiri langsung dari antarmuka web melalui fitur **Tambah / Update Data**:
* Mendukung unggahan file baru format `.xlsx` (struktur data RDG BI-7Day-RR) dan `.csv` (struktur *Historical Data* Investing.com).
* Otomatis melakukan pembersihan format tanggal, *resampling* data harian ke bulanan, pengisian maju (*forward-fill*) kebijakan suku bunga, kalkulasi *spread*, serta pelatihan ulang model prediktif secara *real-time*.
* Dilengkapi fitur ekspor hasil penggabungan data ke format `.csv`.

---

## 🛠️ Teknologi yang Digunakan
* **Frontend:** HTML5, Tailwind CSS (CDN), Vanilla JavaScript (ES6+)
* **Visualisasi Data:** Chart.js
* **Pemrosesan File Excel/CSV:** SheetJS (`xlsx`)
* **AI Engine:** Google Gemini API (dengan penyimpanan kunci lokal via `localStorage`)

---

## 🚀 Cara Menjalankan Proyek
1. *Clone* repositori ini atau unduh file `index.html`.
2. Buka file `index.html` langsung menggunakan peramban web modern (Chrome, Edge, Firefox, atau Safari)—tidak memerlukan instalasi server *backend*.
3. *(Opsional)* Untuk mengaktifkan analisis AI secara penuh pada tab **Preskriptif**, klik tombol **API Key** dan masukkan kunci dari [Google AI Studio](https://aistudio.google.com/).

---

## 📂 Sumber Dataset
* **Suku Bunga Acuan:** BI-7Day-RR / BI Rate (Bank Indonesia, Desember 2016 – November 2026).
* **Imbal Hasil Obligasi:** Data Historis *Yield* Obligasi Pemerintah Indonesia 10 Tahun (Investing.com, Desember 2016 – Desember 2026).
