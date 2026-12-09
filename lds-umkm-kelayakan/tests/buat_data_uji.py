"""Membuat DATA UJI PALSU untuk menguji pipeline tanpa internet.

!!! JANGAN dipakai di dasbor, laporan, atau memo. Angkanya acak, bukan data OJK/BI/BPS. !!!
Berkas ditulis ke folder yang diberikan (bawaan: tests/data_uji/), BUKAN ke data/masuk/.

    python tests/buat_data_uji.py [folder] [jumlah_bulan]
"""
from __future__ import annotations

import csv
import sys
from pathlib import Path

import numpy as np
import pandas as pd

SUMBER = "DATA UJI PALSU - bukan data asli"
SEKTOR = ["Perdagangan Besar dan Eceran", "Industri Pengolahan",
          "Penyediaan Akomodasi dan Makan Minum", "Pertanian, Perburuan dan Kehutanan"]


def buat(folder: Path, n_bulan: int = 36, seed: int = 7) -> None:
    rng = np.random.default_rng(seed)
    folder.mkdir(parents=True, exist_ok=True)
    per = pd.period_range("2023-01", periods=n_bulan, freq="M")
    bi = 5.75 + np.cumsum(rng.choice([0, 0, 0, 0.25, -0.25], n_bulan))
    infl = 3 + np.cumsum(rng.normal(0, 0.2, n_bulan))
    kredit, bunga = [], []
    for i, s in enumerate(SEKTOR):
        baki, npl = 100_000 * (i + 1), 2.5 + i
        for t, p in enumerate(per):
            b = bi[t] + 4 + i * 0.5
            npl = max(0.3, npl + 0.2 * ((2.5 + i) - npl) + 0.15 * (bi[t] - bi[t - 1] if t else 0) * 4 + 0.05 * (infl[t] - 3)
                      + rng.normal(0, 0.12))
            baki *= 1 + rng.normal(0.006, 0.01)
            kredit.append([str(p), "Indonesia", s, f"{baki:.1f}", f"{npl:.2f}", SUMBER])
            bunga.append([str(p), s, f"{b:.2f}", SUMBER])
    makro = [[str(p), "bi_rate", f"{bi[t]:.2f}", SUMBER] for t, p in enumerate(per)]
    makro += [[str(p), "inflasi_yoy", f"{infl[t]:.2f}", SUMBER] for t, p in enumerate(per)]
    pangan = [[f"{p}-15", "cabai_merah", f"{40000 + rng.normal(0, 5000):.0f}", SUMBER] for p in per]
    libur = [[f"{p}-01", "Libur uji", SUMBER] for p in per[::4]]
    tulis = {
        "kredit_umkm.csv": (["periode", "wilayah", "sektor", "baki_debet_miliar", "npl_persen", "sumber"], kredit),
        "suku_bunga_kredit.csv": (["periode", "sektor", "bunga_persen", "sumber"], bunga),
        "makro.csv": (["periode", "indikator", "nilai", "sumber"], makro),
        "harga_pangan.csv": (["tanggal", "komoditas", "harga_rp_kg", "sumber"], pangan),
        "kalender.csv": (["tanggal", "nama_lokal", "sumber"], libur),
    }
    for nama, (kol, baris) in tulis.items():
        with (folder / nama).open("w", encoding="utf-8", newline="") as f:
            w = csv.writer(f)
            w.writerow(kol)
            w.writerows(baris)


if __name__ == "__main__":
    tujuan = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).parent / "data_uji"
    buat(tujuan, int(sys.argv[2]) if len(sys.argv) > 2 else 36)
    print(f"Data uji palsu ditulis ke {tujuan}")
