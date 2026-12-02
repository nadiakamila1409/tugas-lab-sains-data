"""Pemeriksaan mutu data untuk tabel umkm.

Setiap cek mengembalikan (nama, lulus, nilai, catatan).
- Cek "keras" (lulus = 0 menghentikan pembangunan database): kolom, null, id unik,
  kategori valid, nilai tidak negatif.
- Cek "informasi" selalu lulus = 1 tetapi mencatat temuan yang perlu dibaca analis
  (outlier, laba negatif, cicilan nol, dll.).
"""
from __future__ import annotations

import pandas as pd

KOLOM_WAJIB = [
    "ID_UMKM", "Sektor_Usaha", "Pendapatan_Bulanan_Juta", "HPP_Juta",
    "Biaya_Operasional_Juta", "Cicilan_Utang_Juta", "Saldo_Kas_Juta",
    "Lama_Usaha_Bulan", "Status_Kesehatan",
]
SEKTOR_VALID = {"Kuliner / F&B", "Ritel & Perdagangan", "Jasa & Kreatif", "Manufaktur Ringan"}
STATUS_VALID = {"Sehat / Layak Kredit", "Berisiko Likuiditas"}
KOLOM_ANGKA = [
    "Pendapatan_Bulanan_Juta", "HPP_Juta", "Biaya_Operasional_Juta",
    "Cicilan_Utang_Juta", "Saldo_Kas_Juta", "Lama_Usaha_Bulan",
]


def jalankan(df: pd.DataFrame) -> list[tuple[str, int, str, str]]:
    hasil: list[tuple[str, int, str, str]] = []

    def catat(nama: str, lulus: bool, nilai, catatan: str = "") -> None:
        hasil.append((nama, int(bool(lulus)), str(nilai), catatan))

    # --- cek keras ---
    kolom_hilang = [k for k in KOLOM_WAJIB if k not in df.columns]
    catat("kolom_lengkap", not kolom_hilang, len(df.columns),
          f"hilang: {kolom_hilang}" if kolom_hilang else "9 kolom sesuai kamus data")
    if kolom_hilang:
        return hasil  # cek lain tidak bermakna

    catat("jumlah_baris", len(df) > 0, len(df), "baris pada berkas mentah")
    n_null = int(df[KOLOM_WAJIB].isna().sum().sum())
    catat("tidak_ada_nilai_kosong", n_null == 0, n_null, "total sel kosong")
    n_idganda = int(df["ID_UMKM"].duplicated().sum())
    catat("id_unik", n_idganda == 0, n_idganda, "jumlah ID_UMKM ganda")
    sektor_aneh = sorted(set(df["Sektor_Usaha"]) - SEKTOR_VALID)
    catat("sektor_valid", not sektor_aneh, len(sektor_aneh), f"tidak dikenal: {sektor_aneh}")
    status_aneh = sorted(set(df["Status_Kesehatan"]) - STATUS_VALID)
    catat("status_valid", not status_aneh, len(status_aneh), f"tidak dikenal: {status_aneh}")
    bukan_angka = [k for k in KOLOM_ANGKA if not pd.api.types.is_numeric_dtype(df[k])]
    catat("kolom_angka_bertipe_angka", not bukan_angka, len(bukan_angka), str(bukan_angka))
    if bukan_angka:
        return hasil
    negatif = int((df[KOLOM_ANGKA] < 0).sum().sum())
    catat("tidak_ada_nilai_negatif", negatif == 0, negatif, "sel bernilai negatif pada kolom angka")
    catat("pendapatan_positif", bool((df["Pendapatan_Bulanan_Juta"] > 0).all()),
          int((df["Pendapatan_Bulanan_Juta"] <= 0).sum()), "baris dengan pendapatan <= 0")

    # --- cek informasi ---
    dup_isi = int(df.drop(columns=["ID_UMKM"]).duplicated().sum())
    catat("baris_isi_ganda_info", True, dup_isi, "baris dengan isi sama selain ID (informasi)")

    hpp_lebih = int((df["HPP_Juta"] > df["Pendapatan_Bulanan_Juta"]).sum())
    catat("hpp_melebihi_pendapatan_info", True, hpp_lebih, "HPP > pendapatan (informasi)")

    laba = df["Pendapatan_Bulanan_Juta"] - df["HPP_Juta"] - df["Biaya_Operasional_Juta"]
    catat("laba_usaha_negatif_info", True, int((laba < 0).sum()), "pendapatan < HPP + biaya operasional")
    arus = laba - df["Cicilan_Utang_Juta"]
    catat("arus_kas_bersih_negatif_info", True, int((arus < 0).sum()),
          "laba setelah cicilan < 0 (bukan galat data, tetapi sinyal risiko)")
    catat("cicilan_nol_info", True, int((df["Cicilan_Utang_Juta"] == 0).sum()),
          "UMKM tanpa cicilan, DSCR tidak terdefinisi")
    catat("rentang_lama_usaha_info", True,
          f"{int(df['Lama_Usaha_Bulan'].min())}-{int(df['Lama_Usaha_Bulan'].max())} bulan",
          "rentang lama usaha")

    for kol in ["Pendapatan_Bulanan_Juta", "Saldo_Kas_Juta", "Cicilan_Utang_Juta"]:
        q1, q3 = df[kol].quantile([0.25, 0.75])
        batas = q3 + 1.5 * (q3 - q1)
        catat(f"outlier_iqr_{kol}_info", True, int((df[kol] > batas).sum()),
              f"nilai di atas Q3 + 1.5*IQR = {batas:.2f} (informasi, tidak dihapus)")

    return hasil
