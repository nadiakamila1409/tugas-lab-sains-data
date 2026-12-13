# data/masuk/: data asli yang dipakai sistem

Semua berkas di sini dibaca `etl/perbarui.py` setiap pembaruan. **Jangan mengarang angka.** Setiap baris wajib
mengisi kolom `sumber`, supaya angka bisa dicek ulang.

| Berkas | Isi | Sumber | Cara masuk |
|---|---|---|---|
| `kredit_umkm.csv` | Baki debet kredit UMKM bank umum per lapangan usaha per bulan (**data inti**) | Bank Indonesia, SEKI Tabel I.16 | **Otomatis** tiap pembaruan |
| `makro.csv` | Suku bunga kredit modal kerja & investasi bank umum, BI-Rate, inflasi | BI SEKI Tabel I.26 dan I.25.A; BPS | **Otomatis** (inflasi butuh `KUNCI_API`) |
| `kalender.csv` | Hari libur nasional | Nager.Date | **Otomatis** |
| `harga_pangan.csv` | Harga pangan (opsional) | PIHPS Nasional (bi.go.id/hargapangan) | Manual |
| `suku_bunga_kredit.csv` | Suku bunga per sektor (opsional, saat ini kosong) | - | Manual |

## Tabel SEKI Bank Indonesia

Halaman: https://www.bi.go.id/id/statistik/ekonomi-keuangan/seki/Default.aspx (bagian I. Uang dan Bank)

| Tabel | File | Dipakai untuk |
|---|---|---|
| I.16 Posisi Kredit UMKM Bank Umum | `TABEL1_16.xls` | `kredit_umkm.csv`, bagian "Lapangan Usaha" (17 sektor), satuan Miliar Rp |
| I.26 Suku Bunga Pinjaman Rupiah | `TABEL1_26.xls` | `bunga_modal_kerja`, `bunga_investasi` kelompok "Bank Umum", persen per tahun |
| I.25.A Suku Bunga, Diskonto, Imbalan | `TABEL1_25_1.xls` | `bi_rate` (baris "Policy Rate", akhir periode) |

`etl/ambil_otomatis.py` mengunduh ketiganya dari `https://www.bi.go.id/SEKI/tabel/` setiap pembaruan. Angka yang
direvisi BI menimpa angka lama. Kalau unduhan otomatis ditolak situs BI (tercatat di log sebagai catatan), unduh
lewat browser lalu jalankan:

```bash
python etl/ambil_otomatis.py --dari-file TABEL1_16.xls TABEL1_26.xls TABEL1_25_1.xls
python etl/perbarui.py --tanpa-ambil
```

Catatan data:
- **Januari 2025:** BI mengubah cakupan (tanpa kantor cabang bank asing, klasifikasi KBLI 2015 dari LBUT). Bulan ini
  dicatat di `konfigurasi/periode_putus.csv` dan tidak dipakai sebagai pertumbuhan.
- **Agustus 2016:** acuan BI berganti dari BI Rate ke BI 7-Day Reverse Repo Rate; keduanya tercatat sebagai "Policy Rate".
- Kategori "Tidak Teridentifikasi" (hanya sampai 2021, nilainya kecil) tidak dimuat.
- SEKI I.16 **tidak memuat NPL**, jadi kolom `npl_persen` dibiarkan kosong.

## Inflasi lewat WebAPI BPS

1. Daftar gratis di webapi.bps.go.id/developer, buat aplikasi, salin kuncinya.
2. Simpan kunci di GitHub: Settings → Secrets and variables → Actions → New repository secret, nama `KUNCI_API`.
   Untuk mencoba di laptop: `export KUNCI_API=...` (Windows PowerShell: `$env:KUNCI_API="..."`). **Jangan menulis kunci di berkas.**
3. Cari ID variabel tabel dinamis inflasi y-on-y bulanan: `pip install stadata`, lalu di Python
   `import stadata; c = stadata.Client("KUNCI"); c.list_dynamictable(all=False, domain=["0000"])` dan cari judul inflasi.
4. Tulis ID itu di `konfigurasi/sumber_bps.json` pada `"var"`, lalu jalankan `python etl/ambil_otomatis.py` dan cek `makro.csv`.

## Setelah menambah data manual

```bash
python etl/perbarui.py --tanpa-ambil     # cek di laptop dulu
```
Kalau muncul PERINGATAN (misalnya baris ganda), perbaiki berkasnya, jalankan ulang, lalu tulis tindakannya di baris
PERINGATAN pada `log/pembaruan.md` (contoh: "dijalankan ulang setelah baris ganda dihapus (Nadia)").
