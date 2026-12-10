"""Hasil analitik deskriptif dan diagnostik yang dibaca dasbor dan memo (disimpan di hasil/)."""
from __future__ import annotations

import numpy as np
import pandas as pd

PENJELAS = {
    "bunga_kredit": "suku bunga kredit sektor",
    "bi_rate": "BI-Rate",
    "inflasi_yoy": "inflasi tahunan",
    "tumbuh_harga_pangan": "perubahan harga pangan",
    "libur_bulan_depan": "jumlah hari libur bulan depan",
    "tumbuh_kredit": "pertumbuhan kredit sektor",
}


def deskriptif(siap: pd.DataFrame) -> pd.DataFrame:
    """Ringkasan bulan terakhir per sektor: porsi kredit, pertumbuhan setahun, NPL sekarang vs setahun lalu."""
    d = siap.copy()
    akhir = d["periode"].max()
    now = d[d["periode"] == akhir].copy()
    lalu = d[d["periode"] == akhir - 12][["wilayah", "sektor", "baki_debet_miliar", "npl_persen"]]
    now = now.merge(lalu, on=["wilayah", "sektor"], how="left", suffixes=("", "_setahun_lalu"))
    total = now.groupby("wilayah")["baki_debet_miliar"].transform("sum")
    now["porsi_kredit_persen"] = 100 * now["baki_debet_miliar"] / total
    now["tumbuh_setahun_persen"] = 100 * (now["baki_debet_miliar"] / now["baki_debet_miliar_setahun_lalu"] - 1)
    now["periode"] = now["periode"].astype(str)
    kol = ["periode", "wilayah", "sektor", "baki_debet_miliar", "porsi_kredit_persen",
           "tumbuh_setahun_persen", "npl_persen", "npl_persen_setahun_lalu"]
    return now[kol].sort_values("baki_debet_miliar", ascending=False).round(3)


def korelasi(siap: pd.DataFrame, min_obs: int = 8) -> pd.DataFrame:
    """Korelasi antara kondisi bulan ini dan PERUBAHAN NPL bulan depan, per sektor.
    Korelasi bukan sebab-akibat; dipakai untuk menunjuk faktor yang layak diperiksa."""
    d = siap[siap["npl_bulan_depan"].notna()].copy()
    d["naik_npl_depan"] = d["npl_bulan_depan"] - d["npl_persen"]
    hasil = []
    for (wil, sek), g in d.groupby(["wilayah", "sektor"]):
        for f, label in PENJELAS.items():
            pas = g[[f, "naik_npl_depan"]].dropna()
            if len(pas) < min_obs or pas[f].std() == 0:
                continue
            r = float(np.corrcoef(pas[f], pas["naik_npl_depan"])[0, 1])
            hasil.append({"wilayah": wil, "sektor": sek, "faktor": f, "label": label,
                          "korelasi": round(r, 3), "n_bulan": len(pas)})
    return pd.DataFrame(hasil, columns=["wilayah", "sektor", "faktor", "label", "korelasi", "n_bulan"])


def bulan_tertinggi(siap: pd.DataFrame, n: int = 3) -> pd.DataFrame:
    """Bulan dengan NPL tertinggi per sektor, dibandingkan rata-rata sektor itu."""
    kol = ["npl_persen", "bunga_kredit", "bi_rate", "inflasi_yoy", "tumbuh_harga_pangan", "jumlah_libur"]
    hasil = []
    for (wil, sek), g in siap.groupby(["wilayah", "sektor"]):
        g = g.dropna(subset=["npl_persen"])
        rata = g[kol].mean(numeric_only=True)
        for _, r in g.nlargest(n, "npl_persen").iterrows():
            baris = {"wilayah": wil, "sektor": sek, "periode": str(r["periode"])}
            for k in kol:
                baris[k] = r[k]
                baris[f"{k}_rata_sektor"] = rata.get(k)
            hasil.append(baris)
    return pd.DataFrame(hasil).round(3)
