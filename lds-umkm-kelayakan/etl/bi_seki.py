"""Membaca tabel Excel SEKI (Statistik Ekonomi dan Keuangan Indonesia) Bank Indonesia.

Tabel yang dipakai (https://www.bi.go.id/id/statistik/ekonomi-keuangan/seki/Default.aspx):
  I.16   Posisi Kredit UMKM Bank Umum per lapangan usaha (Miliar Rp)  -> kredit_umkm.csv
  I.26   Suku bunga pinjaman rupiah menurut kelompok bank dan jenis    -> makro.csv (bunga_modal_kerja, bunga_investasi)
  I.25.A Suku bunga, diskonto, imbalan (baris "Policy Rate" = BI-Rate)  -> makro.csv (bi_rate)

Setiap tabel terdiri dari beberapa sheet (periode lama dan baru). Sheet yang lebih kanan dianggap lebih baru
dan menimpa periode yang sama dari sheet sebelumnya (angka revisi). Tahun di kepala tabel sering diletakkan
di kolom terakhir tahun itu, jadi tahun dihitung dari urutan bulan: bila bulan kembali ke Jan, tahun bertambah.
"""
from __future__ import annotations

import re

import pandas as pd

BULAN = {"jan": 1, "feb": 2, "mar": 3, "apr": 4, "may": 5, "mei": 5, "jun": 6, "jul": 7, "aug": 8, "agu": 8,
         "agt": 8, "sep": 9, "oct": 10, "okt": 10, "nov": 11, "dec": 12, "des": 12}
URL = "https://www.bi.go.id/SEKI/tabel/{}.xls"


def _bulan(v) -> int | None:
    if pd.isna(v):
        return None
    t = re.sub(r"[^a-z]", "", str(v).strip().lower())[:3]
    return BULAN.get(t)


def _tahun(v) -> int | None:
    if pd.isna(v):
        return None
    t = re.sub(r"[^0-9]", "", str(v))
    return int(t) if len(t) == 4 and 1980 <= int(t) <= 2100 else None


def kolom_periode(df: pd.DataFrame) -> dict[int, str]:
    """{indeks kolom: 'YYYY-MM'} dari baris kepala tabel."""
    baris_bulan = None
    for r in range(min(12, len(df))):
        if sum(_bulan(v) is not None for v in df.iloc[r]) >= 6:
            baris_bulan = r
            break
    if baris_bulan is None:
        return {}
    thn = df.iloc[baris_bulan - 1]
    hasil, cur, prev = {}, None, None
    for c in range(df.shape[1]):
        b = _bulan(df.iat[baris_bulan, c])
        if b is None:
            continue
        lab = _tahun(thn.iloc[c])
        if cur is None:
            cur = lab
            if cur is None:  # tahun hanya tertulis di kolom akhir: cari label pertama, mundur sesuai bulan
                for c2 in range(c, df.shape[1]):
                    if _tahun(thn.iloc[c2]) is not None:
                        cur = _tahun(thn.iloc[c2])
                        # bulan antara c dan c2 dalam tahun yang sama kecuali ada pergantian Jan
                        loncat = sum(1 for c3 in range(c + 1, c2 + 1)
                                     if _bulan(df.iat[baris_bulan, c3]) == 1)
                        cur -= loncat
                        break
        elif prev is not None and b <= prev:
            cur += 1
        prev = b
        if cur is not None:
            hasil[c] = f"{cur:04d}-{b:02d}"
    return hasil


def _label(df: pd.DataFrame, r: int) -> str:
    for c in (2, 1):
        v = df.iat[r, c] if c < df.shape[1] else None
        if pd.notna(v) and str(v).strip():
            return re.sub(r"\s+", " ", str(v)).strip()
    return ""


def _sheets(path) -> list[pd.DataFrame]:
    x = pd.ExcelFile(path)
    return [pd.read_excel(x, s, header=None) for s in x.sheet_names]


def _gabung(potongan: list[dict]) -> dict:
    out: dict = {}
    for p in potongan:  # sheet lebih kanan menimpa
        out.update(p)
    return out


def kredit_umkm(path) -> pd.DataFrame:
    """I.16 -> kolom periode, sektor, baki_debet_miliar (hanya bagian 'Lapangan Usaha')."""
    potongan = []
    for df in _sheets(path):
        per = kolom_periode(df)
        if not per:
            continue
        data, di_bagian = {}, False
        for r in range(len(df)):
            lab = _label(df, r)
            if lab.lower().startswith("lapangan"):
                # Sheet lama (klasifikasi sektor lama) menaruh label di kolom B, bukan C: dilewati
                if pd.isna(df.iat[r, 2]):
                    break
                di_bagian = True
                continue
            if lab.lower().startswith("jenis penggunaan"):
                break
            if not di_bagian or not lab:
                continue
            for c, p in per.items():
                v = pd.to_numeric(df.iat[r, c], errors="coerce")
                if pd.notna(v) and v > 0:
                    data[(p, lab)] = float(v)
        potongan.append(data)
    gab = _gabung(potongan)
    # Hanya sektor yang ada di sheet terbaru (klasifikasi KBLI yang sama); sheet lama memakai nama sektor lain
    terbaru = {s for (_, s) in potongan[-1]} if potongan else set()
    out = pd.DataFrame([(p, s, v) for (p, s), v in gab.items() if s in terbaru],
                       columns=["periode", "sektor", "baki_debet_miliar"])
    out = out[~out["sektor"].str.lower().str.startswith("tidak teridentifikasi")]
    return out.sort_values(["periode", "sektor"]).reset_index(drop=True)


def bunga_kredit_bank_umum(path) -> pd.DataFrame:
    """I.26 -> periode, indikator (bunga_modal_kerja / bunga_investasi), nilai; kelompok 'Bank Umum'."""
    potongan = []
    for df in _sheets(path):
        per = kolom_periode(df)
        if not per:
            continue
        data, kelompok = {}, None
        for r in range(len(df)):
            lab = _label(df, r)
            low = lab.lower()
            if not low.startswith("pinjaman"):
                kelompok = low
                continue
            if kelompok != "bank umum":
                continue
            ind = "bunga_modal_kerja" if "modal kerja" in low else "bunga_investasi" if "investasi" in low else None
            if ind is None:
                continue
            for c, p in per.items():
                v = pd.to_numeric(df.iat[r, c], errors="coerce")
                if pd.notna(v) and v > 0:
                    data[(p, ind)] = float(v)
        potongan.append(data)
    gab = _gabung(potongan)
    return pd.DataFrame([(p, i, v) for (p, i), v in gab.items()], columns=["periode", "indikator", "nilai"]) \
        .sort_values(["periode", "indikator"]).reset_index(drop=True)


def bi_rate(path) -> pd.DataFrame:
    """I.25.A -> periode, indikator='bi_rate', nilai (baris 'Policy Rate', akhir periode)."""
    potongan = []
    for df in _sheets(path):
        per = kolom_periode(df)
        if not per:
            continue
        data = {}
        for r in range(len(df)):
            if _label(df, r).lower() != "policy rate":
                continue
            for c, p in per.items():
                v = pd.to_numeric(df.iat[r, c], errors="coerce")
                if pd.notna(v) and v > 0:
                    data[(p, "bi_rate")] = float(v)
            break
        potongan.append(data)
    gab = _gabung(potongan)
    return pd.DataFrame([(p, i, v) for (p, i), v in gab.items()], columns=["periode", "indikator", "nilai"]) \
        .sort_values("periode").reset_index(drop=True)
