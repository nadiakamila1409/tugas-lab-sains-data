# KENAPA KAMI — Rasional Desain, Data, dan Metode (Final: Tugas Besar)

Dokumen ini menjelaskan alasan di balik pilihan data, target prediksi, arsitektur pembaruan otomatis,
cek mutu, model, dan pemakaian AI pada proyek **Kredit UMKM per Sektor: Sistem Pendukung Keputusan
Penyaluran**. Versi final ini menggantikan `KENAPA-KAMI-VER2.md` (Release Tugas-2), yang tetap disimpan
sebagai arsip.

---

## 1. Kenapa kami mengganti data inti

Data Tugas-2 (`data/raw/Dataset_Keuangan_UMKM_1200.csv`) punya dua masalah yang sudah kami catat sendiri
di `KENAPA-KAMI-VER2.md` bagian 7:

1. **Tidak punya kolom tanggal.** Data potret satu waktu tidak bisa diperbarui terjadwal dan tidak bisa
   dipakai memprediksi "bulan depan".
2. **Sumbernya tidak terkonfirmasi** dan polanya mengarah ke data simulasi.

Atas arahan dosen untuk memakai **data asli**, kami mengganti data inti ke **Bank Indonesia, Statistik
Ekonomi dan Keuangan Indonesia (SEKI) Tabel I.16: Posisi Kredit UMKM Bank Umum per lapangan usaha**.
Alasannya:

- **Resmi dan dapat dicek ulang.** Setiap baris di `data/masuk/kredit_umkm.csv` mencatat sumber dan tanggal unduh.
- **Bulanan dan panjang.** 17 sektor × 125 bulan (Juni 2016 – Oktober 2026), total 2.125 baris.
- **Terus terbit**, sehingga pembaruan terjadwal punya data baru yang nyata untuk dimuat.
- **Masih satu tema** dengan Tugas-2 (pembiayaan UMKM untuk analis kredit), sehingga skrip mutu data,
  pola `param_ambang`, dan tabel referensi makro dari Tugas-2 tetap dapat dipakai ulang.

Data pendukung ("biaya" dan faktor penjelas): suku bunga kredit modal kerja dan investasi bank umum
(SEKI I.26), BI-Rate (SEKI I.25.A), hari libur nasional (Nager.Date), dan inflasi BPS (siap ditarik
lewat WebAPI BPS setelah kunci dipasang).

Penggantian data dilakukan setelah kelompok memperoleh arahan dari dosen melalui kegiatan asistensi atau konsultasi langsung. Dosen mengarahkan kelompok untuk menggunakan data asli dari sumber resmi yang dapat dipertanggungjawabkan. Data inti diganti sebelum pengolahan data, pemodelan, dan pembangunan sistem dilanjutkan.

---

## 2. Kenapa yang diprediksi pertumbuhan kredit, bukan NPL

Rencana awal kami memprediksi rasio kredit bermasalah (NPL) per sektor. Setelah memeriksa seluruh tabel
SEKI bagian I (Uang dan Bank), **tidak ada tabel yang memuat NPL atau kualitas kredit per sektor**.
Statistik Perbankan Indonesia (OJK) yang memuat NPL juga sudah tidak terbit dalam bentuk Excel sejak
data Juli 2025 karena dialihkan ke Portal Data OJK.

Daripada mengisi NPL dengan angka yang tidak bisa diperbarui atau diverifikasi, kami memilih target yang
datanya lengkap: **pertumbuhan baki debet kredit UMKM per sektor bulan depan (%)**. Akibatnya, empat
keputusan analis menjadi:

| # | Pertanyaan analis | Jenis analitik |
|---|---|---|
| 1 | Berapa posisi, porsi, dan pertumbuhan kredit UMKM tiap sektor? | Deskriptif |
| 2 | Kenapa kredit sektor X melambat atau menyusut? | Diagnostik |
| 3 | Dengan suku bunga kredit, BI-Rate, dan inflasi bulan ini, berapa pertumbuhan kredit tiap sektor bulan depan? | Prediktif |
| 4 | Sektor mana yang diprioritaskan, dipantau, atau ditahan penyalurannya? | Preskriptif (diputuskan AI) |

Keputusan bergeser dari "UMKM mana" (Tugas-2) menjadi "sektor mana", karena data resmi yang tersedia
bersifat agregat. Risiko gagal bayar per UMKM tidak lagi dianalisis; ini kami catat sebagai keterbatasan.

---

## 3. Kenapa pembaruan dibuat seperti ini

- **GitHub Actions setiap Senin 06.00 WIB** (`cron: "0 23 * * 0"` UTC), ditambah tombol manual
  `workflow_dispatch` untuk pengujian.
- **Satu perintah untuk seluruh siklus** (`etl/perbarui.py`): ambil data → cek mutu → bangun database →
  evaluasi ulang → analitik → saran AI → satu baris log. Dengan begitu, run manual dan run terjadwal
  selalu melakukan hal yang sama.
- **Database dibangun ulang dari nol setiap kali** dari `data/masuk/`, lalu baru menggantikan database
  lama setelah lengkap. Database setengah jadi tidak pernah dipakai.
- **Kunci tidak pernah ditulis di berkas.** `KUNCI_AI` (Gemini) dan `KUNCI_API` (BPS) disimpan sebagai
  GitHub Secrets.
- **Unduhan BI bisa ditolak situs BI** (tercatat di log sebagai "Connection reset"). Data yang sudah ada
  tetap dipakai, dan file Excel SEKI dapat dimuat manual dengan
  `python etl/ambil_otomatis.py --dari-file ...`. Kami memilih gagal-dengan-catatan daripada gagal-diam-diam.

---

## 4. Kenapa cek mutu memakai ambang ini

Ambang ada di `konfigurasi/param_ambang.csv`, bukan di kode:

- **Baris ganda harus 0** dan **sel kosong maksimal 2%** pada kolom wajib. Bila dilanggar, pemuatan
  dihentikan, PERINGATAN ditulis di log, dan job Actions ditandai gagal supaya terlihat.
- **Cek informasi** tidak menghentikan pemuatan, tetapi dicatat: lonjakan baki debet > 50% per bulan
  (16 kasus, hampir semuanya di sektor Administrasi Pemerintahan yang sangat kecil) dan bulan yang bolong
  (tidak ada).
- Pembaruan terakhir: **27 dari 27 cek lulus**.

**Bulan putus Januari 2025.** BI mengubah cakupan data mulai Januari 2025 (tanpa kantor cabang bank
asing, klasifikasi KBLI 2015 dari LBUT). Perubahan Desember 2024 ke Januari 2025 karena itu bukan
pertumbuhan sungguhan. Bulan ini dicatat di `konfigurasi/periode_putus.csv` dan tidak dipakai untuk
melatih maupun menguji model. Kategori "Tidak Teridentifikasi" (hanya sampai 2021) tidak dimuat.

---

## 5. Kenapa modelnya Ridge dengan baseline rata-rata 3 bulan

- **Model:** regresi Ridge yang memprediksi pertumbuhan kredit bulan depan dari pertumbuhan bulan ini,
  rata-rata 3 bulan, pertumbuhan setahun, perubahan 3 bulan suku bunga kredit dan BI-Rate, hari libur
  bulan depan, pola musiman (bulan kalender), dan dummy sektor. Model linier dipilih agar sumbangan tiap
  faktor bisa ditampilkan di tab Diagnostik. Model disimpan sebagai JSON supaya dapat dibaca manusia.
- **Baseline:** pertumbuhan bulan depan = rata-rata pertumbuhan 3 bulan terakhir sektor itu.
- **Sektor dengan baki debet < Rp5 triliun tidak diprediksi** karena pertumbuhannya terlalu fluktuatif
  (contoh: Administrasi Pemerintahan bisa berubah ±70% per bulan).
- **Uji mundur 12 bulan** (tiap bulan dilatih hanya dengan data sebelumnya): model lebih baik dari
  baseline di **8 dari 12 bulan**, dengan rata-rata MAE **2,27** poin persen dibanding **2,52** poin
  persen untuk baseline (`model/uji-mundur.csv`).
- **Aturan tindak lanjut:** bila model kalah dari baseline 2 kali berturut-turut pada evaluasi ulang,
  model dilatih ulang otomatis.

**Catatan jujur soal "biaya".** Menambahkan variabel suku bunga hanya sedikit mengubah akurasi pada
uji mundur. Koefisien perubahan bunga kredit modal kerja bahkan bertanda positif, yang kemungkinan
mencerminkan permintaan kredit ikut mendorong bunga, bukan bunga yang mendorong kredit. Karena itu,
slider skenario biaya di dasbor kami sebut **pola historis, bukan sebab-akibat**.

---

## 6. Kenapa preskriptif diserahkan ke AI dan bagaimana kami menjaganya

Dosen meminta AI dimasukkan ke dalam sistem dan dibiarkan mencari keputusan dari data. Kami menjaganya
dengan tiga lapis:

1. **AI hanya menerima angka dari sistem** (porsi kredit, pertumbuhan, prediksi, faktor diagnostik
   terkuat, mutu model) dan diperintahkan tidak menambah angka dari luar. Data yang dikirim adalah data
   agregat publik BI, tanpa data pribadi.
2. **Jawaban AI diperiksa otomatis:** semua sektor harus dijawab dan keputusan harus salah satu dari
   prioritas / normal / pantau / tahan. Bila gagal, sistem memakai aturan cadangan dan menandainya jelas
   di dasbor.
3. **AI wajib menandai hal yang tidak didukung data.** Pada pembaruan 13 Desember 2026, AI (Gemini)
   menandai bahwa data NPL tidak tersedia.

Seluruh penggunaan AI selama proses pengerjaan proyek dicatat dalam `LOG-AI.md` sebagai bentuk transparansi, tanggung jawab, dan disiplin penggunaan teknologi AI. Pencatatan mencakup nama alat AI, tujuan penggunaan, bagian pekerjaan yang dibantu, serta proses pemeriksaan ulang yang dilakukan oleh anggota kelompok.

Beberapa penggunaan AI dalam proyek ini meliputi:

1. **ChatGPT:** digunakan untuk membantu penyusunan dan penyempurnaan dokumentasi proyek, penjelasan alasan pemilihan data dan metode, perapian bahasa laporan, serta penyusunan bagian rasional desain dalam dokumen `KENAPA-KAMI.md`.
2. **Claude (Anthropic):** digunakan untuk membantu menyusun kode pipeline (pengambilan data BI, cek mutu, model Ridge, workflow GitHub Actions), dasbor Streamlit, pengujian, README, serta draf awal `KENAPA-KAMI.md`.
3. **Gemini:** digunakan sebagai AI preskriptif dalam sistem untuk menghasilkan rekomendasi keputusan penyaluran kredit berdasarkan data dan hasil analisis yang disediakan oleh sistem.

Penggunaan AI tidak sepenuhnya menggantikan pekerjaan anggota kelompok. Setiap hasil yang dihasilkan AI tetap diperiksa ulang oleh manusia, terutama terkait kesesuaian informasi dengan sumber data, ketepatan angka, logika analisis, kode program, dan hasil yang ditampilkan pada sistem.

Dengan adanya pencatatan tersebut, kelompok berupaya memastikan bahwa AI digunakan sebagai alat bantu dalam proses pengembangan proyek, bukan sebagai pengganti pemahaman, analisis, dan tanggung jawab akademik anggota kelompok.

---

## 7. Pembagian peran

Dalam pelaksanaan proyek Kredit UMKM per Sektor: Sistem Pendukung Keputusan Penyaluran, setiap anggota kelompok memiliki tanggung jawab yang berbeda sesuai dengan pembagian tugas dan fokus pengerjaan masing-masing. Pembagian peran dilakukan untuk memastikan seluruh tahapan proyek dapat berjalan secara terstruktur dan terkoordinasi.

Adapun pembagian peran anggota kelompok adalah sebagai berikut:

1. **Nadia — Penanggung Jawab Pengolahan Data dan ETL**

   Bertanggung jawab terhadap proses pengambilan, pengolahan, dan penyiapan data yang digunakan dalam sistem. Tugasnya mencakup proses ekstraksi, transformasi, dan pemuatan data (ETL), pemeriksaan kualitas data, serta memastikan data yang digunakan sesuai dengan kebutuhan analisis. Nadia juga bertanggung jawab mencatat tindak lanjut pada baris PERINGATAN dalam `log/pembaruan.md` sebagai bagian dari pemantauan kualitas dan pembaruan data.

2. **Aliqa — Penanggung Jawab Laporan dan Dokumentasi**

   Bertanggung jawab terhadap penyusunan laporan dan dokumentasi proyek. Tugasnya meliputi penyusunan penjelasan mengenai latar belakang, metodologi, alasan pemilihan data, hasil pengembangan, serta dokumentasi keseluruhan proses pengerjaan proyek agar dapat dipahami dan dipertanggungjawabkan.

3. **Fitri — Penanggung Jawab Model Prediksi dan Dashboard**

   Bertanggung jawab terhadap pengembangan model prediksi serta penyajian hasil analisis melalui dashboard. Tugasnya mencakup pengembangan model Ridge, evaluasi hasil prediksi, analisis performa model, serta penyajian informasi dan visualisasi yang mendukung proses pengambilan keputusan dalam sistem.

Pembagian tugas tersebut dilaksanakan secara terkoordinasi dan saling mendukung. Setiap anggota tetap bertanggung jawab terhadap hasil pekerjaan masing-masing serta berkontribusi dalam penyelesaian proyek secara keseluruhan.

---

## 8. Keterbatasan

1. **Data agregat nasional per sektor.** Sistem tidak menilai UMKM satu per satu dan tidak membedakan provinsi.
2. **Tidak ada NPL.** Yang dianalisis adalah arah penyaluran kredit, bukan risiko gagal bayar.
3. **Jeda terbit data BI sekitar 1–2 bulan.** "Bulan depan" berarti bulan setelah data terakhir yang terbit.
4. **Korelasi bukan sebab-akibat.** Kaitan faktor dan sumbangan faktor di tab Diagnostik bersifat asosiatif.
5. **Jadwal pengerjaan dipadatkan.** Karena data diganti di tengah pengerjaan, tahapan `tb-m1` sampai
   `tb-m3` berjalan lebih rapat daripada rencana empat minggu.
