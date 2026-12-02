# Instruksi untuk agen AI

Proyek kuliah: sistem penilaian kelayakan dan risiko likuiditas UMKM untuk analis kredit. Baca `README.md` dulu.

## Aturan kerja
- Bahasa dokumen dan komentar kode: Indonesia. Nama berkas dan kolom: huruf kecil dengan garis bawah.
- Jangan mengarang data atau angka. Jika sumber tidak bisa diakses, tulis `[ISI]` dan katakan apa yang kurang.
- Jangan mengubah atau menghapus berkas di `data/raw/`. Perubahan data dilakukan lewat skrip di `etl/`.
- Database harus selalu bisa dibuat ulang: `python etl/build_db.py` lalu `python etl/jalankan_query.py` harus berjalan tanpa langkah manual.
- Setiap perubahan skema (`schema/`) harus diikuti pembaruan `README.md` dan `laporan-mutu-data.md`.
- Angka di dokumen (`sql/HASIL-DAN-TAFSIRAN.md`, laporan) harus sama dengan `sql/hasil/*.csv`. Jalankan ulang query sebelum mengubah tafsiran.
- Jangan melakukan commit kunci API, kata sandi, atau data pribadi. Repo ini publik.
- Tafsiran harus menyebut keterbatasan: data potret satu waktu, sumber belum terkonfirmasi, korelasi bukan sebab-akibat.

## Istilah
- DSCR = laba usaha ÷ cicilan. Rasio cicilan = cicilan ÷ pendapatan. Semua per bulan, juta rupiah.
- Ambang keputusan ada di tabel `param_ambang`; jangan menulis angka ambang langsung di kode.

## Commit
- Pesan commit singkat dalam bahasa Indonesia, satu perubahan per commit.
- Jika dibuat bersama agen AI, akhiri pesan dengan baris `Co-authored-by: <nama agen> <email agen>`.

## Perintah
```
python etl/build_db.py
python etl/jalankan_query.py
```
