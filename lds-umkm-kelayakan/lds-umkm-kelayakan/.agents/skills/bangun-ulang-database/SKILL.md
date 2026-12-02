---
name: bangun-ulang-database
description: Membangun ulang database umkm.db dari nol, menjalankan 8 query, dan memeriksa bahwa angka di dokumen sama dengan hasil query. Pakai setiap kali skema, ETL, atau query berubah.
---

# Bangun ulang database dan periksa konsistensi

1. Dari folder utama repo jalankan `python etl/build_db.py`. Jika keluar dengan kode bukan 0, baca pesan kesalahan; jangan lanjut.
2. Jalankan `python etl/jalankan_query.py`. Hasilnya tersimpan di `sql/hasil/*.csv`.
3. Buka `sql/HASIL-DAN-TAFSIRAN.md` dan `laporan-mutu-data.md`. Bandingkan setiap angka dengan CSV dan tabel `log_mutu_data`.
4. Jika ada angka berbeda, perbaiki dokumen (bukan CSV) dan sebutkan angka mana yang diubah.
5. Laporkan: jumlah cek mutu yang lulus, query yang berubah hasilnya, dan dokumen yang diperbarui.

Jangan mengubah `data/raw/`. Jangan menambah angka yang tidak ada di hasil query.
