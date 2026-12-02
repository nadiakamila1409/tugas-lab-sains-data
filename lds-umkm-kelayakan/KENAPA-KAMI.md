# KENAPA KAMI — Rasional Desain, Data, dan Metode (Versi 2: Release Tugas-2)

Dokumen ini menjelaskan alasan di balik pilihan masalah, arsitektur database, keputusan mutu data,
metode analisis 8 query, serta pemilihan *harness* AI pada proyek **Sistem Penilaian Kelayakan dan
Risiko Likuiditas UMKM**. Versi 2 disusun sebagai bagian dari **Release Tugas-2** setelah database,
skrip ETL, cek mutu data, dan 8 query deskriptif–diagnostik selesai diverifikasi dari nol.

---

## 1. Kenapa kami memilih topik dan 4 keputusan analis kredit ini

Pembiayaan mikro dan UMKM sering dinilai secara subjektif atau hanya melihat besarnya omzet dan
saldo kas. Padahal, risiko gagal bayar kerap datang dari margin yang terlalu tipis atau beban
cicilan yang tidak sebanding dengan arus kas bulanan. Karena itu, kami memfokuskan sistem ini
untuk satu pengambil keputusan yang spesifik—**analis kredit atau pengelola pembiayaan mikro**—dan
menurunkannya ke empat keputusan operasional:

1. **Prediktif:** UMKM mana yang layak dibiayai.
2. **Diagnostik:** UMKM mana yang perlu pendampingan lebih dulu, dan jenis pendampingan apa yang dibutuhkan.
3. **Preskriptif:** Berapa besar cicilan bulanan yang aman.
4. **Uji tekan (*stress test*):** UMKM mana yang harus masuk daftar pantau ketika biaya modal, harga bahan baku, atau musim berubah.

Keempat keputusan ini membuat setiap tahap analitik (dari query SQL di Tugas-2 hingga pemodelan dan
dasbor di Tugas-3) langsung terhubung ke tindakan nyata analis kredit, bukan sekadar eksplorasi statistik.

---

## 2. Kenapa kami membagi data ke 4 kategori dan tidak menggabungnya per baris

Dataset inti (`data/raw/Dataset_Keuangan_UMKM_1200.csv`, 1.200 baris) hanya mencatat kondisi keuangan
UMKM pada satu waktu (*cross-sectional*) tanpa kolom tanggal maupun lokasi. Oleh karena itu:

- **Kategori 1 (Profil keuangan UMKM)** dimuat ke tabel `umkm` dan `dim_sektor` sebagai fondasi penilaian.
- **Kategori 2–4** (`ref_makro` untuk BI-Rate/inflasi/bunga KUR, `ref_harga_pangan` untuk harga bahan
  baku PIHPS Nasional, serta `ref_kalender` dan `ref_minat_publik` untuk faktor musiman) sengaja
  **tidak digabungkan per baris** ke tabel `umkm`, melainkan disiapkan sebagai skenario **uji tekan**
  pada Tugas-3. Menggabungkan data makro berdimensi waktu ke potret satu waktu tanpa tanggal transaksi
  akan menimbulkan asumsi waktu yang keliru.

---

## 3. Kenapa kami merancang skema SQLite, view turunan, dan `param_ambang` terpisah

Berdasarkan audit terhadap `schema/01_schema.sql`, `schema/02_views.sql`, dan `etl/`:

1. **Database dapat dibangun ulang dari nol (*reproducible*).** `etl/build_db.py` selalu menghapus dan
   membangun ulang `db/umkm.db` dari data mentah di `data/raw/` tanpa menyentuh file sumbernya.
2. **Rumus keuangan dipusatkan di view (`v_umkm_fitur` dan `v_umkm_diagnosis`).** Fitur turunan
   (`laba_usaha_juta`, `arus_kas_bersih_juta`, `margin`, `rasio_cicilan`, `dscr`, dan
   `bulan_kas_bertahan`) dihitung konsisten di tingkat database agar tidak terjadi perbedaan rumus antar
   query atau antar anggota tim.
3. **Ambang diagnosis dipisahkan ke tabel `param_ambang`.** Nilai `dscr_min` (`1,25`),
   `rasio_cicilan_maks` (`0,25`), `margin_min` (`0,15`), dan `bulan_kas_min` (`1,0`) tidak ditulis
   langsung di dalam kode SQL maupun Python. Pemisahan ini memudahkan analis kredit menyesuaikan
   kebijakan risiko tanpa mengubah kode query.

---

## 4. Kenapa kami mempertahankan outlier dan memisahkan cek keras vs informasi (Versi 2)

Pada `etl/quality_checks.py` dan `laporan-mutu-data.md`, pemeriksaan mutu data mencatat **19 baris**
di tabel `log_mutu_data` (18 cek data mentah + 1 cek `muat_lengkap` 1.200/1.200 baris), dan seluruhnya lulus:

- **Outlier tetap dipertahankan** (42 UMKM pada pendapatan `> 118,28` juta, 67 pada saldo kas
  `> 240,93` juta, dan 50 pada cicilan `> 24,25` juta) karena UMKM beromzet besar adalah bagian nyata
  dari portofolio pembiayaan. Menghapus outlier justru membuang kasus penting yang paling rentan
  (terbukti di Q03 bahwa kuartil pendapatan tertinggi memiliki persentase berisiko tertinggi: **61,3%**).
  Untuk mengantisipasi distorsi rata-rata, Tugas-3 akan melengkapi analisis dengan nilai median.
- **Satu UMKM dengan laba usaha negatif tetap dipertahankan**, serta **289 UMKM (24,1%)** dengan
  arus kas bersih negatif dicatat sebagai sinyal risiko (cek informasi), bukan galat data.
- **Tidak dilakukan imputasi** karena seluruh 9 kolom pada 1.200 baris bebas nilai kosong (`0` sel kosong).

---

## 5. Kenapa temuan 8 query Tugas-2 mengubah asumsi dasar penilaian kredit

Hasil dari 8 query di `sql/q01`–`q08` (konsisten 100% antara `sql/hasil/*.csv` dan `sql/HASIL-DAN-TAFSIRAN.md`)
memberi landasan kuat untuk model di Tugas-3:

- **Sektor dan struktur biaya jauh lebih menentukan daripada ukuran usaha maupun usia usaha:**
  Ritel & Perdagangan berisiko **71,0%** (rata-rata margin **17,5%**, arus kas negatif **47,3%**),
  sedangkan Jasa & Kreatif hanya **28,2%** berisiko (rata-rata margin **38,3%**, arus kas negatif **3,3%**).
  Sebaliknya, kuartil omzet tertinggi justru paling berisiko (**61,3%**), dan usia usaha (Q08) serta
  bulan kas bertahan (Q04: 49,2%–56,0% di semua kelompok) bukan pembeda yang kuat.
- **Pendampingan harus dibedakan per sektor (Q06):** UMKM berisiko di Ritel lebih dominan mengalami
  DSCR rendah (**78,4%**) dan margin tipis (**52,6%**), sedangkan Kuliner & Jasa bermargin relatif sehat
  namun tertekan cicilan berat (**47,2%** dan **45,6%**).
- **Label tidak boleh dipercaya mentah-mentah (Q07):** Terdapat **123 UMKM (~10%)** yang labelnya
  tidak selaras dengan indikator keuangan (**97** berlabel berisiko tanpa satu pun tanda bahaya dan
  **26** berlabel sehat dengan ≥2 tanda bahaya). Kasus ini menjadi bahan tinjauan manual dan peringatan
  penting bagi pemodelan prediktif di Tugas-3.

---

## 6. Kenapa kami menggunakan Antigravity sebagai harness AI

Sebagaimana dicatat pada `HARNESS.md`, tim (**Nadia, Aliqa, Fitri**) menggunakan **Antigravity (Google)**
dengan paket **Gratis** karena:

- Mendukung instruksi proyek terpusat (`AGENTS.md`) yang mewajibkan penulisan berbahasa Indonesia,
  larangan mengubah `data/raw/`, kewajiban menjaga kesesuaian angka dengan `sql/hasil/*.csv`, serta
  pelacakan kolaborasi melalui baris `Co-authored-by` pada commit GitHub (bukti commit:
  `dd188f57beb63df35f78e915f4a9f00247207e56`).
- Mendukung *Agent Skills* lokal di `.agents/skills/bangun-ulang-database/SKILL.md` untuk mengotomasi
  verifikasi bangun ulang database dan konsistensi dokumen setiap ada perubahan.
- Pembagian peran tim (berdasarkan `docs/rencana-antigravity.md`): **[ISI: konfirmasi pembagian peran Anggota A / B / C antara Nadia, Aliqa, dan Fitri]**.

---

## 7. Keterbatasan yang wajib dicatat pada Release Tugas-2

Seluruh tafsiran pada versi ini memiliki tiga keterbatasan utama yang tidak boleh diabaikan:
1. **Data potret satu waktu:** Tidak memiliki dimensi waktu sehingga tidak dapat memodelkan tren atau proyeksi arus kas historis.
2. **Sumber dataset belum terkonfirmasi:** Asal data, tanggal unduh, dan lisensi pada `README.md` serta `laporan-mutu-data.md` masih bertanda **`[ISI]`**, dan aturan pelabelan `Status_Kesehatan` tidak diketahui. Hingga sumber terkonfirmasi, dataset ini diperlakukan sebagai **data simulasi** dan hasil analisis merupakan **latihan metode**.
3. **Korelasi bukan sebab-akibat:** Pola antar sektor, ukuran usaha, dan risiko likuiditas yang ditemukan pada query Q01–Q08 bersifat asosiatif pada data potret satu waktu, bukan bukti hubungan kausal.
