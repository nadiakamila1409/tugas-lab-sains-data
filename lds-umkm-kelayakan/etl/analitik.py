"""Hasil analitik deskriptif dan diagnostik yang dibaca dasbor dan memo (disimpan di hasil/)."""
from __future__ import annotations

import numpy as np
import pandas as pd

from model_kredit import LABEL

PENJELAS = {k: LABEL[k] for k in ["ubah_bunga_modal_kerja", "ubah_bunga_investasi", "ubah_bi_rate", "inflasi_yoy",
                                    "tumbuh_harga_pangan", "libur_bulan_depan", "tumbuh_kredit"]}


def deskriptif(siap: pd.DataFrame) -> pd.DataFrame:
    """Ringkasan bulan terakhir per sektor: posisi, porsi, pertumbuhan bulan ini dan setahun."""
    akhir = siap["periode"].max()
    now = siap[siap["periode"] == akhir].copy()
    total = now.groupby("wilayah")["baki_debet_miliar"].transform("sum")
    now["porsi_kredit_persen"] = 100 * now["baki_debet_miliar"] / total
    now["periode"] = now["periode"].astype(str)
    kol = ["periode", "wilayah", "sektor", "baki_debet_miliar", "porsi_kredit_persen",
           "tumbuh_kredit", "tumbuh_setahun"]
    if now["npl_persen"].notna().any():
        kol.append("npl_persen")
    return now[kol].sort_values("baki_debet_miliar", ascending=False).round(3)


def korelasi(siap: pd.DataFrame, min_baki: float, min_obs: int = 24) -> pd.DataFrame:
    """Korelasi antara kondisi bulan ini dan pertumbuhan kredit BULAN DEPAN, per sektor.
    Korelasi bukan sebab-akibat; dipakai untuk menunjuk faktor yang layak diperiksa."""
    d = siap[siap["tumbuh_bulan_depan"].notna() & (siap["baki_debet_miliar"] >= min_baki)]
    hasil = []
    for (wil, sek), g in d.groupby(["wilayah", "sektor"]):
        for f, label in PENJELAS.items():
            pas = g[[f, "tumbuh_bulan_depan"]].dropna()
            if len(pas) < min_obs or pas[f].std() == 0:
                continue
            r = float(np.corrcoef(pas[f], pas["tumbuh_bulan_depan"])[0, 1])
            hasil.append({"wilayah": wil, "sektor": sek, "faktor": f, "label": label,
                          "korelasi": round(r, 3), "n_bulan": len(pas)})
    return pd.DataFrame(hasil, columns=["wilayah", "sektor", "faktor", "label", "korelasi", "n_bulan"])


def bulan_ekstrem(siap: pd.DataFrame, n: int = 3) -> pd.DataFrame:
    """Bulan dengan penyusutan kredit terdalam per sektor, dibanding kondisi rata-rata sektor itu."""
    kol = ["tumbuh_kredit", "bunga_modal_kerja", "bunga_investasi", "bi_rate", "inflasi_yoy",
           "tumbuh_harga_pangan", "jumlah_libur"]
    hasil = []
    for (wil, sek), g in siap.groupby(["wilayah", "sektor"]):
        g = g.dropna(subset=["tumbuh_kredit"])
        if g.empty:
            continue
        rata = g[kol].mean(numeric_only=True)
        for _, r in g.nsmallest(n, "tumbuh_kredit").iterrows():
            baris = {"wilayah": wil, "sektor": sek, "periode": str(r["periode"])}
            for k in kol:
                baris[k] = r[k]
                baris[f"{k}_rata_sektor"] = rata.get(k)
            hasil.append(baris)
    return pd.DataFrame(hasil).round(3)
