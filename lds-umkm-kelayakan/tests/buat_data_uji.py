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


def buat(folder: Path, n_bulan: int = 48, seed: int = 7) -> None:
    rng = np.random.default_rng(seed)
    folder.mkdir(parents=True, exist_ok=True)
    per = pd.period_range("2022-01", periods=n_bulan, freq="M")
    bi = 5.75 + np.cumsum(rng.choice([0, 0, 0, 0.25, -0.25], n_bulan))
    infl = 3 + np.cumsum(rng.normal(0, 0.2, n_bulan))
    bmk = bi + 3.5 + rng.normal(0, 0.05, n_bulan)
    kredit, bunga = [], []
    for i, s in enumerate(SEKTOR):
        baki = 100_000 * (i + 1)
        for t, p in enumerate(per):
            ubah_bunga = bmk[t - 1] - bmk[t - 2] if t >= 2 else 0
            tumbuh = 0.6 + (1.5 if p.month == 12 else 0) - 0.8 * ubah_bunga + rng.normal(0, 0.4)
            baki *= 1 + tumbuh / 100
            kredit.append([str(p), "Indonesia", s, f"{baki:.1f}", "", SUMBER])
    makro_bmk = [[str(p), "bunga_modal_kerja", f"{bmk[t]:.2f}", SUMBER] for t, p in enumerate(per)]
    makro = makro_bmk + [[str(p), "bi_rate", f"{bi[t]:.2f}", SUMBER] for t, p in enumerate(per)]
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
    buat(tujuan, int(sys.argv[2]) if len(sys.argv) > 2 else 48)
    print(f"Data uji palsu ditulis ke {tujuan}")
