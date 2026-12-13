"""Model prediktif: PERTUMBUHAN kredit UMKM per sektor BULAN DEPAN (Butir 2 prediktif, Butir 3b evaluasi ulang).

Ide: "bulan ini biaya kredit (suku bunga) dan kondisi makro segini -> kredit UMKM sektor X bulan depan
tumbuh/menyusut berapa persen".
- Target  : pertumbuhan baki debet kredit UMKM bulan depan (%), per sektor.
- Model   : regresi Ridge dari kondisi bulan ini (pertumbuhan bulan ini dan rata-rata 3 bulan,
            pertumbuhan setahun, PERUBAHAN 3 bulan suku bunga kredit modal kerja/investasi dan BI-Rate,
            inflasi,
            perubahan harga pangan, jumlah hari libur bulan depan, bulan kalender bulan depan, dummy sektor).
- Baseline: pertumbuhan bulan depan = rata-rata pertumbuhan 3 bulan terakhir sektor itu.
- Bulan "putus" (konfigurasi/periode_putus.csv), misalnya perubahan cakupan data BI Jan 2025,
  tidak dipakai sebagai target latih maupun uji.
- Model disimpan sebagai JSON (model/model_kredit.json), bukan pickle, supaya bisa dibaca manusia.
"""
from __future__ import annotations

import csv
import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.linear_model import Ridge

FITUR_ANGKA = ["tumbuh_kredit", "tumbuh_3bln", "tumbuh_setahun", "ubah_bunga_modal_kerja", "ubah_bunga_investasi",
               "ubah_bi_rate", "inflasi_yoy", "tumbuh_harga_pangan", "libur_bulan_depan"]
# Fitur yang boleh diubah pengguna di dasbor (skenario "biaya tertentu")
FITUR_SKENARIO = ["ubah_bunga_modal_kerja", "ubah_bunga_investasi", "ubah_bi_rate", "inflasi_yoy"]
BIAYA = ["bunga_modal_kerja", "bunga_investasi", "bi_rate"]
LABEL = {
    "tumbuh_kredit": "pertumbuhan kredit bulan ini",
    "tumbuh_3bln": "rata-rata pertumbuhan 3 bulan",
    "tumbuh_setahun": "pertumbuhan kredit setahun",
    "bunga_modal_kerja": "suku bunga kredit modal kerja",
    "bunga_investasi": "suku bunga kredit investasi",
    "bi_rate": "BI-Rate",
    "ubah_bunga_modal_kerja": "perubahan 3 bulan bunga kredit modal kerja",
    "ubah_bunga_investasi": "perubahan 3 bulan bunga kredit investasi",
    "ubah_bi_rate": "perubahan 3 bulan BI-Rate",
    "inflasi_yoy": "inflasi tahunan",
    "tumbuh_harga_pangan": "perubahan harga pangan",
    "libur_bulan_depan": "jumlah hari libur bulan depan",
    "musim": "pola musiman bulan depan",
}


def baca_periode_putus(path: Path) -> set[str]:
    if not path.exists():
        return set()
    with path.open(encoding="utf-8", newline="") as f:
        return {r["periode"].strip() for r in csv.DictReader(f)}


def siapkan(panel: pd.DataFrame, putus: set[str] | None = None) -> pd.DataFrame:
    """Tambah fitur bulan ini dan target bulan depan untuk tiap (wilayah, sektor)."""
    d = panel.copy()
    for k in FITUR_ANGKA + BIAYA + ["baki_debet_miliar", "harga_pangan_rata", "jumlah_libur"]:
        if k not in d:
            d[k] = np.nan
        d[k] = pd.to_numeric(d[k], errors="coerce")
    d["periode"] = pd.PeriodIndex(d["periode"], freq="M")
    d = d.sort_values(["wilayah", "sektor", "periode"]).reset_index(drop=True)
    g = d.groupby(["wilayah", "sektor"])
    d["tumbuh_kredit"] = g["baki_debet_miliar"].pct_change(fill_method=None) * 100
    # Bulan putus: perubahan bulan itu bukan pertumbuhan sungguhan
    putus = {pd.Period(p, freq="M") for p in (putus or set())}
    d.loc[d["periode"].isin(putus), "tumbuh_kredit"] = np.nan
    g = d.groupby(["wilayah", "sektor"])
    d["tumbuh_3bln"] = g["tumbuh_kredit"].transform(lambda s: s.rolling(3, min_periods=2).mean())
    d["tumbuh_setahun"] = g["baki_debet_miliar"].pct_change(12, fill_method=None) * 100
    d["tumbuh_harga_pangan"] = g["harga_pangan_rata"].pct_change(fill_method=None) * 100
    for k in BIAYA:
        d[f"ubah_{k}"] = g[k].diff(3)
    d["tumbuh_bulan_depan"] = g["tumbuh_kredit"].shift(-1)
    d["periode_depan"] = g["periode"].shift(-1)
    d["libur_bulan_depan"] = g["jumlah_libur"].shift(-1)  # kalender libur sudah diketahui sejak awal
    tidak_urut = d["periode_depan"].notna() & (d["periode_depan"] != d["periode"] + 1)
    d.loc[tidak_urut, ["tumbuh_bulan_depan", "periode_depan"]] = np.nan
    d["bulan_depan"] = (d["periode"] + 1).dt.month
    return d


def _fitur_dipakai(latih: pd.DataFrame) -> list[str]:
    # Fitur yang hampir seluruhnya kosong (mis. suku bunga belum diisi) tidak dipakai
    return [f for f in FITUR_ANGKA if latih[f].notna().mean() >= 0.8]


def _matriks(d: pd.DataFrame, m: dict) -> np.ndarray:
    x = d[m["fitur"]].astype(float).fillna(pd.Series(m["isi_kosong"])).to_numpy()
    x = (x - np.array(m["rata"])) / np.array(m["sd"])
    bagian = [x]
    if m["sektor"]:
        bagian.append(np.column_stack([(d["sektor"] == s).astype(float).to_numpy() for s in m["sektor"]]))
    # Musiman: dummy bulan kalender bulan depan (Januari jadi acuan)
    bagian.append(np.column_stack([(d["bulan_depan"] == b).astype(float).to_numpy() for b in range(2, 13)]))
    return np.hstack(bagian)


def baris_layak(siap: pd.DataFrame, min_baki: float) -> pd.Series:
    return siap["baki_debet_miliar"] >= min_baki


def latih(siap: pd.DataFrame, min_baki: float, sampai: pd.Period | None = None, alpha: float = 5.0) -> dict | None:
    """Latih dengan semua baris yang target-nya <= `sampai` (None = semua)."""
    data = siap[siap["tumbuh_bulan_depan"].notna() & siap["tumbuh_kredit"].notna() & baris_layak(siap, min_baki)]
    if sampai is not None:
        data = data[data["periode_depan"] <= sampai]
    if data["periode"].nunique() < 12 or len(data) < 30:
        return None
    fitur = _fitur_dipakai(data)
    isi = data[fitur].median().fillna(0)
    x = data[fitur].astype(float).fillna(isi)
    rata, sd = x.mean(), x.std(ddof=0).replace(0, 1).fillna(1)
    m = {"fitur": fitur, "isi_kosong": {k: float(v) for k, v in isi.items()},
         "rata": [float(v) for v in rata], "sd": [float(v) for v in sd],
         "sektor": sorted(data["sektor"].unique().tolist())[1:],  # satu sektor jadi acuan
         "alpha": alpha, "min_baki": min_baki}
    y = data["tumbuh_bulan_depan"].clip(-30, 30).to_numpy()  # pencilan ekstrem dipotong saat melatih
    reg = Ridge(alpha=alpha).fit(_matriks(data, m), y)
    m["koef"] = [float(c) for c in reg.coef_]
    m["intersep"] = float(reg.intercept_)
    m["dilatih_sampai"] = str(data["periode_depan"].max())
    m["n_baris"] = int(len(data))
    return m


def prediksi(m: dict, d: pd.DataFrame) -> np.ndarray:
    return _matriks(d, m) @ np.array(m["koef"]) + m["intersep"]


def baseline(d: pd.DataFrame) -> np.ndarray:
    return d["tumbuh_3bln"].fillna(d["tumbuh_kredit"]).fillna(0).to_numpy(dtype=float)


def evaluasi_bulan(m: dict, siap: pd.DataFrame, bulan: pd.Period) -> dict | None:
    """MAE model vs baseline untuk bulan `bulan` (prediksi dibuat dari data bulan sebelumnya)."""
    d = siap[(siap["periode_depan"] == bulan) & siap["tumbuh_bulan_depan"].notna()
             & siap["tumbuh_kredit"].notna() & baris_layak(siap, m["min_baki"])]
    if d.empty:
        return None
    benar = d["tumbuh_bulan_depan"].to_numpy()
    mae_model = float(np.mean(np.abs(prediksi(m, d) - benar)))
    mae_base = float(np.mean(np.abs(baseline(d) - benar)))
    return {"periode_dievaluasi": str(bulan), "mae_model": round(mae_model, 4),
            "mae_baseline": round(mae_base, 4), "n_sektor": int(len(d))}


def uji_mundur(siap: pd.DataFrame, min_baki: float, n_bulan: int = 12) -> pd.DataFrame:
    """Uji awal: untuk tiap bulan terakhir, latih hanya dengan data sebelum bulan itu."""
    bulan_target = sorted(siap.loc[siap["tumbuh_bulan_depan"].notna(), "periode_depan"].unique())[-n_bulan:]
    hasil = []
    for b in bulan_target:
        m = latih(siap, min_baki, sampai=b - 1)
        if m is None:
            continue
        e = evaluasi_bulan(m, siap, b)
        if e:
            hasil.append(e)
    return pd.DataFrame(hasil)


def prediksi_bulan_depan(m: dict, siap: pd.DataFrame, ubah: dict[str, float] | None = None) -> pd.DataFrame:
    """Prediksi untuk bulan setelah data terakhir. `ubah` = skenario, mis. {'ubah_bunga_modal_kerja': +1.0}
    berarti bunga modal kerja naik 1 poin persen lebih tinggi dari kenyataan, untuk semua sektor."""
    akhir = siap.groupby(["wilayah", "sektor"]).tail(1).copy()
    akhir = akhir[akhir["tumbuh_kredit"].notna() & baris_layak(akhir, m["min_baki"])]
    for k, v in (ubah or {}).items():
        if k in akhir:
            akhir[k] = akhir[k].astype(float).fillna(m["isi_kosong"].get(k, 0)) + v
    akhir["tumbuh_prediksi"] = prediksi(m, akhir)
    akhir["baki_prediksi_miliar"] = akhir["baki_debet_miliar"] * (1 + akhir["tumbuh_prediksi"] / 100)
    akhir["periode_prediksi"] = (akhir["periode"] + 1).astype(str)
    akhir["periode"] = akhir["periode"].astype(str)
    return akhir[["wilayah", "sektor", "periode", "baki_debet_miliar", "tumbuh_kredit", "tumbuh_setahun",
                  "periode_prediksi", "tumbuh_prediksi", "baki_prediksi_miliar"]]


def kontribusi(m: dict, baris: pd.DataFrame) -> pd.DataFrame:
    """Sumbangan tiap faktor (poin persen pertumbuhan) terhadap prediksi, dibanding kondisi rata-rata."""
    x = (baris[m["fitur"]].astype(float).fillna(pd.Series(m["isi_kosong"])).to_numpy()
         - np.array(m["rata"])) / np.array(m["sd"])
    koef = np.array(m["koef"][: len(m["fitur"])])
    out = pd.DataFrame(x * koef, columns=m["fitur"], index=baris.index)
    n_sek = len(m["sektor"])
    musim = np.array(m["koef"][len(m["fitur"]) + n_sek:])
    bulan = baris["bulan_depan"].to_numpy()
    out["musim"] = [musim[b - 2] if b >= 2 else 0.0 for b in bulan]
    return out


def simpan(m: dict, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(m, indent=2, ensure_ascii=False), encoding="utf-8")


def muat(path: Path) -> dict | None:
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None
