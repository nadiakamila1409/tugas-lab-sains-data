# Rencana kerja dengan Antigravity (tim 3 orang)

Pembagian peran yang disarankan (sesuaikan dengan kelompok):
- **Anggota A (pemasang harness):** memasang Antigravity, menjalankan prompt di bawah, membuat commit bersama agen, menjaga `HARNESS.md`.
- **Anggota B (data):** mengunduh data BI-Rate, inflasi, bunga KUR, dan PIHPS dari situs resmi, merapikan ke `data/external/*.csv`, menjalankan `fetch_external.py`.
- **Anggota C (dokumen):** `KENAPA-KAMI.md`, memeriksa tafsiran query, menyiapkan laporan dan slide.

## Paket Dasar 3: langkah dan prompt

1. **Pilih (15 menit):** buka dokumentasi Antigravity. Sudah dicek: skill di `.agents/skills/`, instruksi di `AGENTS.md`, ada paket gratis untuk individu. Cek ulang biaya.
2. **Pasang (10 menit):** pasang di laptop anggota A, masuk dengan akun masing-masing.
3. **Buka repo (5 menit):** buka folder repo di Antigravity, lalu prompt:
   > Baca README.md dan AGENTS.md, lalu ringkas proyek ini dalam dua kalimat.
4. **Commit pertama (10 menit):** prompt:
   > Isi bagian "Bukti GitHub" di HARNESS.md dengan placeholder yang akan saya ganti, buat commit kecil dengan pesan berbahasa Indonesia, tambahkan baris Co-authored-by agen di akhir pesan, lalu push ke branch main.

   Setelah push, salin tautan commit ke `HARNESS.md`. Cek di GitHub bahwa pesan commit memuat baris `Co-authored-by`;
   jika tidak muncul otomatis, minta agen mengubah pesan commit berikutnya.

## Prompt untuk tahap berikutnya

**Setelah Tugas-2 diunggah:**
> Jalankan skill bangun-ulang-database. Laporkan jumlah cek mutu yang lulus dan apakah angka di sql/HASIL-DAN-TAFSIRAN.md sama dengan sql/hasil/*.csv.

**Tugas-3 (model, preskriptif, dasbor):**
> Baca AGENTS.md dan sql/HASIL-DAN-TAFSIRAN.md. Buat model/ berisi klasifikasi status UMKM dengan validasi silang 5 lipatan, dibandingkan dengan pembanding sederhana (aturan: arus kas bersih > 0 berarti sehat) dan pembanding kelas terbanyak. Laporkan akurasi, presisi, recall, dan matriks konfusi. Jangan memakai kolom Status_Kesehatan sebagai fitur. Simpan hasil di model/hasil/.

> Buat preskriptif/ yang menghitung cicilan maksimum aman per UMKM agar DSCR tidak kurang dari ambang di tabel param_ambang, dan tabel rekomendasi: layak dibiayai, perlu pendampingan (sebut penyebab dominan), atau daftar pantau.

> Buat dasbor/ (satu halaman web) yang membaca db/umkm.db dan menjawab empat keputusan di README, dengan pembanding sederhana ditampilkan di samping prediksi.

**Final (otomatis):**
> Buat alur GitHub Actions terjadwal yang menjalankan fetch_external.py, build_db.py, cek mutu, evaluasi ulang model, dan menulis log pembaruan ke repo. Jangan menyimpan kunci API di repo; pakai GitHub Secrets jika perlu.

## Tips
- Setiap prompt besar: minta agen membuat rencana dulu, tinjau, baru jalankan.
- Selalu jalankan `python etl/build_db.py` setelah agen mengubah sesuatu.
- Simpan percakapan atau tangkapan layar penting sebagai bahan `KENAPA-KAMI.md`.
