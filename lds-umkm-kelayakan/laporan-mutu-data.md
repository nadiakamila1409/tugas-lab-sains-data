# Laporan Mutu Data

Dibuat dari tabel `log_mutu_data` di `db/umkm.db` (dijalankan oleh `etl/build_db.py`, aturan cek ada di
`etl/quality_checks.py`). Cek diulang setiap database dibangun.

## 1. Sumber dan keterbatasan data

| Hal | Keterangan |
|---|---|
| Berkas | `data/raw/Dataset_Keuangan_UMKM_1200.csv` (1.200 baris, 9 kolom) |
| Sumber asli | **[ISI: tautan atau nama pemberi data, tanggal unduh, lisensi]**. Sumber belum terkonfirmasi. |
| Satuan | Juta rupiah per bulan (pendapatan, HPP, biaya operasional, cicilan); saldo kas dalam juta rupiah; lama usaha dalam bulan |
| Cakupan waktu | Tidak ada kolom tanggal, jadi data adalah potret satu waktu |
| Cakupan wilayah | Tidak ada kolom lokasi |
| Label | `Status_Kesehatan` (2 kelas). Aturan pelabelan tidak diketahui |

Dua keterbatasan penting:
1. **Tidak ada dimensi waktu.** Prediksi arus kas ke depan tidak dapat dibuat dari data ini, dan data
   eksternal (harga, suku bunga) tidak dapat digabung per baris. Data eksternal dipakai sebagai skenario
   uji tekan.
2. **Data kemungkinan hasil simulasi.** Bulan kas bertahan (saldo ÷ biaya bulanan) hanya berkisar
   0,6–3,5 bulan, dan hampir sama di kedua kelas. Pola serapi ini jarang muncul pada data nyata. Sampai
   sumbernya terkonfirmasi, hasil analisis diperlakukan sebagai latihan metode, bukan temuan tentang UMKM
   sebenarnya.

## 2. Hasil pemeriksaan

19 baris tercatat di `log_mutu_data` (18 cek pada data mentah ditambah 1 cek kelengkapan muat),
semuanya lulus. Cek bertanda *informasi* tidak menggagalkan pembangunan database tetapi dicatat karena
relevan bagi analis.

| Cek | Jenis | Hasil | Arti |
|---|---|---|---|
| Kolom lengkap | keras | 9 kolom | Sesuai kamus data |
| Jumlah baris | keras | 1.200 | Sama dengan jumlah baris di database (`muat_lengkap` 1.200/1.200) |
| Nilai kosong | keras | 0 | Tidak ada sel kosong |
| ID unik | keras | 0 duplikat | Setiap UMKM satu baris |
| Sektor dan status valid | keras | 0 tak dikenal | 4 sektor, 2 status |
| Kolom angka bertipe angka | keras | 0 salah tipe | |
| Nilai negatif | keras | 0 | |
| Pendapatan > 0 | keras | 0 pelanggaran | |
| Baris berisi sama selain ID | informasi | 0 | |
| HPP melebihi pendapatan | informasi | 0 | |
| Laba usaha negatif | informasi | 1 | Satu UMKM biayanya melebihi pendapatan |
| Arus kas bersih negatif | informasi | 289 (24,1%) | Bukan galat data, melainkan sinyal risiko (lihat Q02) |
| Cicilan nol | informasi | 0 | DSCR terdefinisi untuk semua UMKM |
| Rentang lama usaha | informasi | 3–119 bulan | Tidak ada nilai tidak masuk akal |
| Outlier pendapatan (> Q3 + 1,5×IQR = 118,28) | informasi | 42 (3,5%) | |
| Outlier saldo kas (> 240,93) | informasi | 67 (5,6%) | |
| Outlier cicilan (> 24,25) | informasi | 50 (4,2%) | |

## 3. Keputusan penanganan

- **Outlier dipertahankan.** UMKM besar adalah bagian nyata dari portofolio lembaga pembiayaan; menghapusnya
  akan membuang kasus yang justru penting dinilai. Analisis memakai rata-rata dan akan dilengkapi median
  pada Tugas-3 supaya tidak terdistorsi.
- **Satu UMKM dengan laba usaha negatif dipertahankan** dan tetap dihitung di semua query.
- **Tidak ada imputasi** karena tidak ada nilai kosong.
- **Ambang diagnosis** (DSCR < 1,25; margin < 15%; cicilan > 25% pendapatan; kas < 1 bulan biaya)
  disimpan di tabel `param_ambang` agar bisa diubah. DSCR 1,25 adalah acuan umum analisis kredit; tiga ambang
  lain ditetapkan oleh tim dan dicek pada data (lihat Q05–Q07), bukan berasal dari standar resmi.

## 4. Temuan mutu yang perlu dipantau

- **Konsistensi label (Q07):** 97 UMKM berlabel berisiko tanpa satu pun tanda bahaya, dan 26 UMKM
  berlabel sehat dengan ≥2 tanda bahaya. Total 123 UMKM (sekitar 10% dari 1.200) perlu ditinjau manual.
- **Label bukan kebenaran mutlak.** Model di Tugas-3 akan meniru label ini, jadi akurasinya mencerminkan
  kesesuaian dengan aturan pelabel, bukan ketepatan menilai usaha sebenarnya.
- **Tabel data eksternal masih kosong** (`ref_makro`, `ref_harga_pangan`, `ref_kalender`,
  `ref_minat_publik`) sampai `etl/fetch_external.py` dijalankan. Cek mutu untuk tabel tersebut
  (kelengkapan tanggal, rentang nilai) akan ditambahkan setelah datanya terisi.

## 5. Cara mengulang pemeriksaan

```
python etl/build_db.py
```
Hasil terbaru ada di tabel `log_mutu_data`; cek kegagalan keras menghentikan proses dengan pesan kesalahan.
