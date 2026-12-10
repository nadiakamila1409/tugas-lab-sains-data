# data/masuk/: data asli yang dipakai sistem

Semua berkas di sini dibaca `etl/perbarui.py` setiap pembaruan. **Jangan mengarang angka.** Setiap baris wajib
mengisi kolom `sumber` (nama publikasi + bulan terbit + nomor tabel), supaya angka bisa dicek ulang.

| Berkas | Isi | Cara masuk | Siapa |
|---|---|---|---|
| `kredit_umkm.csv` | Baki debet kredit UMKM dan NPL per sektor per bulan (**data inti**) | Manual, sebulan sekali | Penanggung jawab data |
| `suku_bunga_kredit.csv` | Suku bunga rata-rata kredit per sektor per bulan ("biaya") | Manual, sebulan sekali | Penanggung jawab data |
| `makro.csv` | BI-Rate, inflasi tahunan, bunga KUR | Inflasi: **otomatis** (WebAPI BPS). BI-Rate dan bunga KUR: manual saat berubah | Otomatis + PJ data |
| `harga_pangan.csv` | Harga pangan (PIHPS) | Manual, boleh mingguan | Anggota yang ditunjuk |
| `kalender.csv` | Hari libur nasional | **Otomatis** (Nager.Date) | - |

## 1. `kredit_umkm.csv` (data inti)

Kolom: `periode,wilayah,sektor,baki_debet_miliar,npl_persen,sumber`

```
periode,wilayah,sektor,baki_debet_miliar,npl_persen,sumber
2026-08,Indonesia,Perdagangan Besar dan Eceran,[ISI],[ISI],OJK SPI Agustus 2026 Tabel [ISI]
```

- `periode` = bulan data (YYYY-MM), bukan bulan terbit.
- `wilayah` = `Indonesia`, atau nama provinsi kalau memakai SEKDA (misalnya `Jawa Tengah`). Jangan dicampur dalam satu analisis tanpa alasan.
- `sektor` = nama lapangan usaha **persis sama setiap bulan** (salin dari tabel sumber). Beda satu huruf dianggap sektor lain.
- `baki_debet_miliar` = posisi kredit dalam **miliar rupiah**. Banyak tabel memakai miliar; kalau sumbernya triliun, kalikan 1.000.
- `npl_persen` = rasio NPL gross (%). Boleh kosong kalau tidak tersedia untuk bulan itu.
- Isi **minimal 24 bulan ke belakang** sekaligus di awal. Model baru dilatih setelah ada 12 bulan, dan butuh beberapa bulan tambahan untuk uji.

Sumber yang disarankan (pilih satu, lalu konsisten):
1. **Statistik Perbankan Indonesia (SPI), OJK**: terbit bulanan, ada versi Excel. Situs: ojk.go.id → Data dan Statistik → Perbankan →
   Statistik Perbankan Indonesia. Cari tabel kredit UMKM menurut lapangan usaha dan tabel NPL menurut sektor ekonomi.
   Kalau NPL khusus UMKM per sektor tidak tersedia, pakai NPL kredit bank umum per sektor ekonomi dan **tulis itu di `sumber` dan `KENAPA-KAMI.md`**.
2. **Statistik Kredit UMKM / SEKI, Bank Indonesia**: bi.go.id → Statistik → SEKI (tabel kredit UMKM per lapangan usaha).
3. **SEKDA Bank Indonesia** untuk satu provinsi (misalnya Jawa Tengah): publikasi bulanan per daerah yang memuat kredit UMKM.

## 2. `suku_bunga_kredit.csv`

Kolom: `periode,sektor,bunga_persen,sumber`. Sumber: SPI/SEKI, tabel suku bunga rata-rata kredit bank umum menurut sektor ekonomi.
Pakai nama sektor yang sama dengan `kredit_umkm.csv`. Kalau bunga per sektor tidak tersedia, biarkan berkas ini hanya berisi judul kolom;
model akan memakai BI-Rate dan bunga KUR sebagai pengganti "biaya".

## 3. `makro.csv`

Kolom: `periode,indikator,nilai,sumber`, dengan `indikator` salah satu dari `bi_rate`, `inflasi_yoy`, `bunga_kur`.

- **Inflasi: otomatis lewat WebAPI BPS.**
  1. Daftar gratis di webapi.bps.go.id/developer, buat aplikasi, salin kuncinya.
  2. Simpan kunci di GitHub: Settings → Secrets and variables → Actions → New repository secret, nama `KUNCI_API`.
     Untuk mencoba di laptop: `export KUNCI_API=...` (Windows PowerShell: `$env:KUNCI_API="..."`). **Jangan menulis kunci di berkas.**
  3. Cari ID variabel tabel dinamis inflasi y-on-y bulanan. Caranya: `pip install stadata`, lalu di Python
     `import stadata; c = stadata.Client("KUNCI"); c.list_dynamictable(all=False, domain=["0000"])` dan cari judul inflasi.
  4. Tulis ID itu di `konfigurasi/sumber_bps.json` pada `"var"`, lalu jalankan `python etl/ambil_otomatis.py` dan cek `makro.csv`.
- **BI-Rate**: bi.go.id → Statistik → BI-Rate. Tambah satu baris per bulan (pakai nilai yang berlaku di akhir bulan).
- **Bunga KUR**: ekon.go.id. Satu baris per bulan selama bunga itu berlaku.

## 4. `harga_pangan.csv`

Kolom: `tanggal,komoditas,harga_rp_kg,sumber`. Sumber: PIHPS Nasional (bi.go.id/hargapangan), unduh Excel untuk
provinsi/kota yang sama dengan `wilayah`. Rata-rata per bulan dihitung otomatis.

## Setelah menambah data

```bash
python etl/perbarui.py --tanpa-ambil     # cek di laptop dulu
```
Kalau muncul PERINGATAN (misalnya baris ganda), perbaiki berkasnya, jalankan ulang, lalu tulis tindakannya di baris
PERINGATAN pada `log/pembaruan.md` (contoh: "dijalankan ulang setelah baris ganda dihapus (Nadia)").
