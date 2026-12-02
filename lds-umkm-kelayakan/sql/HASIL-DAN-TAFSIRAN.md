# Hasil dan Tafsiran 8 Query (Tugas-2)

Semua angka di bawah berasal dari `sql/hasil/*.csv`, hasil menjalankan `python etl/jalankan_query.py`
pada `db/umkm.db` (1.200 UMKM). Rumus fitur turunan ada di `schema/02_views.sql`; ambang diagnosis
ada di tabel `param_ambang`.

Keputusan analis kredit yang dibantu: **(1)** UMKM mana yang layak dibiayai, **(2)** mana yang perlu
pendampingan dulu, **(3)** berapa cicilan yang aman, **(4)** mana yang masuk daftar pantau.

## Deskriptif

### Q01 Profil per sektor (`q01_profil_per_sektor.sql`)
| Sektor | UMKM | Rata-rata margin | Berisiko |
|---|---|---|---|
| Ritel & Perdagangan | 300 | 17,5% | 71,0% |
| Manufaktur Ringan | 200 | 22,1% | 58,5% |
| Kuliner / F&B | 459 | 30,5% | 46,2% |
| Jasa & Kreatif | 241 | 38,3% | 28,2% |

**Tafsiran.** Urutan sektor berdasarkan persentase berisiko sama persis dengan urutan margin dari
terendah ke tertinggi. Margin tipis tampaknya penyebab struktural di sektor yang berisiko. Rata-rata
cicilan terhadap pendapatan hampir sama di semua sektor (14,5%–17,1%), sehingga beban cicilan saja
tidak menjelaskan perbedaan antar sektor. **Untuk keputusan 1:** sektor perlu menjadi pertimbangan
dalam menilai kelayakan.

### Q02 Sebaran arus kas bersih (`q02_sebaran_arus_kas.sql`)
Dari 1.200 UMKM, **289 (24,1%)** memiliki arus kas bersih negatif setelah cicilan. Persentasenya:
Ritel 47,3%, Manufaktur 30,5%, Kuliner 17,0%, Jasa 3,3%. Rata-rata arus kas bersih Ritel hanya
Rp0,44 juta per bulan, dan yang terendah mencapai −Rp24,22 juta.

**Tafsiran.** Hampir separuh UMKM Ritel tidak mampu menutup cicilan dari operasionalnya. Menambah
pembiayaan ke kelompok ini tanpa menurunkan cicilan akan memperburuk keadaan. **Untuk keputusan 3:**
batas cicilan perlu dihitung per UMKM, bukan satu angka untuk semua.

### Q03 Ukuran usaha (`q03_ukuran_usaha.sql`)
Persentase berisiko per kuartil pendapatan: 47,0% · 48,0% · 47,0% · **61,3%** (kuartil 4, pendapatan
Rp63,9–133,8 juta). Rata-rata margin kuartil 4 adalah 21,5%, lebih rendah daripada kuartil lain
(28,6%–30,3%).

**Tafsiran.** Usaha terbesar justru paling berisiko, bukan paling aman. Kemungkinan penjelasannya
adalah komposisi sektor (Ritel dan Manufaktur lebih banyak di pendapatan tinggi) dan margin yang
lebih tipis. Hubungan sebab-akibatnya belum diuji; ini hanya korelasi pada data potret satu waktu.
**Untuk keputusan 1:** omzet besar tidak boleh dipakai sebagai tanda kelayakan.

### Q04 Kas bertahan (`q04_kas_bertahan.sql`)
Persentase berisiko menurut kelompok kas bertahan: <1 bulan 56,0% · 1–<2 bulan 50,8% ·
2–<3 bulan 49,2% · ≥3 bulan 50,0%.

**Tafsiran.** Hampir tidak ada hubungan antara kas bertahan dan status. Saldo kas yang besar tidak
membuat UMKM lebih layak. **Untuk keputusan 1:** jangan menjadikan saldo kas sebagai syarat utama.

## Diagnostik

### Q05 Pembeda status (`q05_pembeda_status.sql`)
| Indikator | Sehat | Berisiko |
|---|---|---|
| Rata-rata margin | 32,5% | 22,5% |
| Rata-rata cicilan / pendapatan | 11,4% | 21,0% |
| Rata-rata DSCR | 5,31 | 1,37 |
| Rata-rata arus kas bersih | Rp9,25 juta | −Rp0,05 juta |
| Rata-rata bulan kas bertahan | 2,03 | 1,99 |
| Rata-rata saldo kas | Rp75,6 juta | Rp107,1 juta |

**Tafsiran.** DSCR, arus kas bersih, margin, dan rasio cicilan membedakan kedua kelompok dengan jelas.
Bulan kas bertahan hampir sama, dan saldo kas kelompok berisiko justru lebih besar (karena lebih banyak
UMKM Ritel dan Manufaktur yang bersaldo besar). Rata-rata DSCR kelompok sehat tinggi karena dipengaruhi
nilai ekstrem; ini perlu dicek ulang dengan median di Tugas-3.

### Q06 Penyebab risiko per sektor (`q06_penyebab_per_sektor.sql`)
Persentase di bawah dihitung dari UMKM berisiko di tiap sektor dan **tidak saling lepas** (satu UMKM
dapat punya beberapa penyebab).

| Sektor | Berisiko | DSCR rendah | Margin tipis | Cicilan berat | Arus kas negatif |
|---|---|---|---|---|---|
| Ritel & Perdagangan | 213 | 78,4% | 52,6% | 33,8% | 63,8% |
| Kuliner / F&B | 212 | 59,9% | 9,9% | 47,2% | 34,0% |
| Manufaktur Ringan | 117 | 67,5% | 26,5% | 30,8% | 43,6% |
| Jasa & Kreatif | 68 | 25,0% | 0,0% | 45,6% | 11,8% |

**Tafsiran.** Penyebabnya berbeda per sektor, jadi pendampingan harus berbeda juga: Ritel butuh
perbaikan margin (harga jual atau HPP), sedangkan Kuliner dan Jasa lebih butuh restrukturisasi cicilan
karena margin mereka relatif sehat. **Untuk keputusan 2:** pendampingan sebaiknya diarahkan menurut
penyebab dominan. Sebanyak 97 UMKM berisiko tidak memiliki satu pun tanda bahaya (lihat Q07).

### Q07 Konsistensi label (`q07_anomali_label.sql`)
- Berlabel sehat dengan ≥2 tanda bahaya: 20 + 6 = **26 UMKM (4,4% dari 590 yang sehat)**.
- Berlabel berisiko tanpa satu pun tanda bahaya: **97 UMKM (15,9% dari yang berisiko)**.
- Sebanyak 79,8% UMKM sehat tidak punya tanda bahaya sama sekali.

**Tafsiran.** Label sebagian besar sejalan dengan indikator keuangan, tetapi tidak sepenuhnya. Aturan
pelabelan aslinya tidak diketahui, sehingga 123 UMKM ini (97 + 26) perlu ditinjau manual oleh analis.
**Untuk keputusan 1:** keputusan tidak boleh hanya bergantung pada label.

### Q08 Lama usaha (`q08_lama_usaha.sql`)
Tidak ada pola monoton. Persen berisiko Jasa & Kreatif berkisar 18,2%–32,1% dan Kuliner 42,4%–48,5% di
semua kelompok usia. Ritel turun dari 75,5% (<2 tahun) menjadi 60,0% (≥8 tahun), sedangkan Manufaktur
justru naik dari 50,0% menjadi 71,4%.

**Tafsiran.** Usia usaha bukan pembeda yang andal; perbedaan antar sektor jauh lebih besar daripada
perbedaan antar usia. Kelompok per sektor dan usia berisi 40–151 UMKM, jadi selisih kecil bisa
kebetulan. **Untuk keputusan 1:** jangan memberi poin kelayakan hanya karena usaha sudah lama.

## Ringkasan temuan untuk Tugas-3
1. Pembeda terkuat: DSCR, arus kas bersih, margin, rasio cicilan. Pembeda terlemah: bulan kas bertahan, saldo kas, lama usaha.
2. Sektor sangat menentukan: Ritel paling rentan, Jasa paling aman.
3. Pendampingan perlu dibedakan menurut penyebab (margin vs cicilan).
4. Label status perlu diperlakukan hati-hati karena 123 UMKM tidak konsisten dengan indikatornya.
