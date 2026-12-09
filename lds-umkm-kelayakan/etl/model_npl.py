"""Model prediktif: NPL kredit UMKM per sektor BULAN DEPAN (Butir 2 prediktif, Butir 3b evaluasi ulang).

Ide: "bulan ini biaya kredit dan kondisi makro segini -> NPL bulan depan berapa".
- Model   : regresi Ridge yang memprediksi PERUBAHAN NPL bulan depan dari kondisi bulan ini
            (NPL sekarang, perubahan NPL, pertumbuhan kredit, suku bunga kredit, BI-Rate, inflasi,
            perubahan harga pangan, jumlah hari libur bulan depan, dan dummy sektor).
- Baseline: NPL bulan depan = NPL bulan ini (tebakan "tidak berubah").
- Model disimpan sebagai JSON (model/model_npl.json), bukan pickle, supaya bisa dibaca manusia.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.linear_model import Ridge

FITUR_ANGKA = ["npl_persen", "d_npl", "tumbuh_kredit", "bunga_kredit", "bi_rate", "inflasi_yoy",
               "tumbuh_harga_pangan", "libur_bulan_depan"]
# Fitur yang boleh diubah pengguna di dasbor (skenario "biaya tertentu")
FITUR_SKENARIO = ["bunga_kredit", "bi_rate", "inflasi_yoy"]


def siapkan(panel: pd.DataFrame) -> pd.DataFrame:
    """Tambah fitur bulan ini dan target bulan depan untuk tiap (wilayah, sektor)."""
    d = panel.copy()
    d["periode"] = pd.PeriodIndex(d["periode"], freq="M")
    d = d.sort_values(["wilayah", "sektor", "periode"]).reset_index(drop=True)
    g = d.groupby(["wilayah", "sektor"])
    d["d_npl"] = g["npl_persen"].diff()
    d["tumbuh_kredit"] = g["baki_debet_miliar"].pct_change(fill_method=None) * 100
    d["tumbuh_harga_pangan"] = g["harga_pangan_rata"].pct_change(fill_method=None) * 100
    d["npl_bulan_depan"] = g["npl_persen"].shift(-1)
    d["periode_depan"] = g["periode"].shift(-1)
    # Hari libur bulan depan sudah diketahui sejak awal (kalender), jadi sah dipakai.
    d["libur_bulan_depan"] = g["jumlah_libur"].shift(-1)
    # Hanya pasangan bulan berurutan yang dipakai sebagai target
    tidak_urut = d["periode_depan"].notna() & (d["periode_depan"] != d["periode"] + 1)
    d.loc[tidak_urut, ["npl_bulan_depan", "periode_depan"]] = np.nan
    return d


def _fitur_dipakai(latih: pd.DataFrame) -> list[str]:
    # Fitur yang hampir seluruhnya kosong (mis. data bunga belum diisi) tidak dipakai
    return [f for f in FITUR_ANGKA if latih[f].notna().mean() >= 0.8]


def _matriks(d: pd.DataFrame, m: dict) -> np.ndarray:
    x = d[m["fitur"]].astype(float).fillna(pd.Series(m["isi_kosong"])).to_numpy()
    x = (x - np.array(m["rata"])) / np.array(m["sd"])
    dummies = np.column_stack([(d["sektor"] == s).astype(float).to_numpy() for s in m["sektor"]]) \
        if m["sektor"] else np.empty((len(d), 0))
    return np.hstack([x, dummies])


def latih(siap: pd.DataFrame, sampai: pd.Period | None = None, alpha: float = 1.0) -> dict | None:
    """Latih dengan semua baris yang target-nya <= `sampai` (None = semua)."""
    data = siap[siap["npl_bulan_depan"].notna() & siap["npl_persen"].notna()]
    if sampai is not None:
        data = data[data["periode_depan"] <= sampai]
    if data["periode"].nunique() < 3 or len(data) < 10:
        return None
    fitur = _fitur_dipakai(data)
    isi = data[fitur].median().fillna(0)
    x = data[fitur].astype(float).fillna(isi)
    rata, sd = x.mean(), x.std(ddof=0).replace(0, 1).fillna(1)
    m = {"fitur": fitur, "isi_kosong": {k: float(v) for k, v in isi.items()},
         "rata": [float(v) for v in rata], "sd": [float(v) for v in sd],
         "sektor": sorted(data["sektor"].unique().tolist())[1:],  # satu sektor jadi acuan
         "alpha": alpha}
    y = (data["npl_bulan_depan"] - data["npl_persen"]).to_numpy()
    reg = Ridge(alpha=alpha).fit(_matriks(data, m), y)
    m["koef"] = [float(c) for c in reg.coef_]
    m["intersep"] = float(reg.intercept_)
    m["dilatih_sampai"] = str(data["periode_depan"].max())
    m["n_baris"] = int(len(data))
    return m


def prediksi(m: dict, d: pd.DataFrame) -> np.ndarray:
    ubah = _matriks(d, m) @ np.array(m["koef"]) + m["intersep"]
    return np.clip(d["npl_persen"].to_numpy(dtype=float) + ubah, 0, 100)


def evaluasi_bulan(m: dict, siap: pd.DataFrame, bulan: pd.Period) -> dict | None:
    """MAE model vs baseline untuk bulan `bulan` (prediksi dibuat dari data bulan sebelumnya)."""
    d = siap[(siap["periode_depan"] == bulan) & siap["npl_bulan_depan"].notna() & siap["npl_persen"].notna()]
    if d.empty:
        return None
    benar = d["npl_bulan_depan"].to_numpy()
    mae_model = float(np.mean(np.abs(prediksi(m, d) - benar)))
    mae_base = float(np.mean(np.abs(d["npl_persen"].to_numpy() - benar)))
    return {"periode_dievaluasi": str(bulan), "mae_model": round(mae_model, 4),
            "mae_baseline": round(mae_base, 4), "n_sektor": int(len(d))}


def uji_mundur(siap: pd.DataFrame, n_bulan: int = 6) -> pd.DataFrame:
    """Uji awal: untuk tiap bulan terakhir, latih hanya dengan data sebelum bulan itu."""
    bulan_target = sorted(siap["periode_depan"].dropna().unique())[-n_bulan:]
    hasil = []
    for b in bulan_target:
        m = latih(siap, sampai=b - 1)
        if m is None:
            continue
        e = evaluasi_bulan(m, siap, b)
        if e:
            hasil.append(e)
    return pd.DataFrame(hasil)


def prediksi_bulan_depan(m: dict, siap: pd.DataFrame, ubah: dict[str, float] | None = None) -> pd.DataFrame:
    """Prediksi untuk bulan setelah data terakhir. `ubah` = skenario, mis. {'bunga_kredit': +1.0}
    menambah nilai fitur itu (poin persen) untuk semua sektor."""
    akhir = siap.groupby(["wilayah", "sektor"]).tail(1).copy()
    akhir = akhir[akhir["npl_persen"].notna()]
    for k, v in (ubah or {}).items():
        if k in akhir:
            akhir[k] = akhir[k].astype(float).fillna(m["isi_kosong"].get(k, 0)) + v
    akhir["npl_prediksi"] = prediksi(m, akhir)
    akhir["periode_prediksi"] = (akhir["periode"] + 1).astype(str)
    akhir["periode"] = akhir["periode"].astype(str)
    return akhir[["wilayah", "sektor", "periode", "npl_persen", "periode_prediksi", "npl_prediksi"]]


def kontribusi(m: dict, baris: pd.DataFrame) -> pd.DataFrame:
    """Sumbangan tiap fitur (dalam poin persen NPL) terhadap prediksi perubahan, untuk diagnostik."""
    x = (baris[m["fitur"]].astype(float).fillna(pd.Series(m["isi_kosong"])).to_numpy()
         - np.array(m["rata"])) / np.array(m["sd"])
    koef = np.array(m["koef"][: len(m["fitur"])])
    return pd.DataFrame(x * koef, columns=m["fitur"], index=baris.index)


def simpan(m: dict, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(m, indent=2, ensure_ascii=False), encoding="utf-8")


def muat(path: Path) -> dict | None:
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None
