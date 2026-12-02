"""Membangun database SQLite dari nol.

Pemakaian (dari folder utama repo):
    python etl/build_db.py

Langkah: baca CSV mentah -> cek mutu -> buat skema -> muat data -> buat view -> catat log mutu.
Jika ada cek keras yang gagal, database tidak dibuat.
"""
from __future__ import annotations

import sqlite3
import sys
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import quality_checks  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
CSV_MENTAH = ROOT / "data" / "raw" / "Dataset_Keuangan_UMKM_1200.csv"
DB_PATH = ROOT / "db" / "umkm.db"
SKEMA = ROOT / "schema" / "01_schema.sql"
VIEW = ROOT / "schema" / "02_views.sql"

AMBANG = [
    ("dscr_min", 1.25,
     "Batas bawah DSCR (laba usaha / cicilan). 1,25 adalah acuan umum analisis kredit."),
    ("rasio_cicilan_maks", 0.25,
     "Cicilan maksimum sebagai bagian dari pendapatan bulanan."),
    ("margin_min", 0.15,
     "Margin laba usaha minimum terhadap pendapatan."),
    ("bulan_kas_min", 1.0,
     "Saldo kas minimum dalam bulan biaya (HPP + operasional + cicilan)."),
]


def main() -> int:
    if not CSV_MENTAH.exists():
        print(f"Berkas tidak ditemukan: {CSV_MENTAH}", file=sys.stderr)
        return 1

    df = pd.read_csv(CSV_MENTAH, encoding="utf-8")
    cek = quality_checks.jalankan(df)
    gagal = [c for c in cek if c[1] == 0]
    waktu = datetime.now(timezone.utc).isoformat(timespec="seconds")

    if gagal:
        for nama, _, nilai, catatan in gagal:
            print(f"GAGAL {nama}: {nilai} {catatan}", file=sys.stderr)
        print("Database tidak dibuat karena ada cek mutu keras yang gagal.", file=sys.stderr)
        return 2

    DB_PATH.parent.mkdir(exist_ok=True)
    if DB_PATH.exists():
        DB_PATH.unlink()
    conn = sqlite3.connect(DB_PATH)
    try:
        conn.executescript(SKEMA.read_text(encoding="utf-8"))

        sektor = sorted(df["Sektor_Usaha"].unique())
        conn.executemany("INSERT INTO dim_sektor (sektor_id, nama_sektor) VALUES (?, ?)",
                         list(enumerate(sektor, start=1)))
        id_sektor = {nama: i for i, nama in enumerate(sektor, start=1)}

        baris = [
            (r.ID_UMKM, id_sektor[r.Sektor_Usaha], r.Pendapatan_Bulanan_Juta, r.HPP_Juta,
             r.Biaya_Operasional_Juta, r.Cicilan_Utang_Juta, r.Saldo_Kas_Juta,
             int(r.Lama_Usaha_Bulan), r.Status_Kesehatan)
            for r in df.itertuples(index=False)
        ]
        conn.executemany(
            "INSERT INTO umkm VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", baris)
        conn.executemany("INSERT INTO param_ambang VALUES (?, ?, ?)", AMBANG)
        conn.executescript(VIEW.read_text(encoding="utf-8"))

        conn.executemany(
            "INSERT INTO log_mutu_data (dijalankan, nama_cek, lulus, nilai, catatan) VALUES (?, ?, ?, ?, ?)",
            [(waktu, n, l, v, c) for n, l, v, c in cek])

        # Pemeriksaan setelah muat: jumlah baris di database = jumlah baris di CSV
        n_db = conn.execute("SELECT COUNT(*) FROM umkm").fetchone()[0]
        lulus = int(n_db == len(df))
        conn.execute(
            "INSERT INTO log_mutu_data (dijalankan, nama_cek, lulus, nilai, catatan) VALUES (?, ?, ?, ?, ?)",
            (waktu, "muat_lengkap", lulus, f"{n_db}/{len(df)}", "baris di database vs baris di CSV"))
        conn.commit()
        if not lulus:
            print("Jumlah baris di database tidak sama dengan CSV.", file=sys.stderr)
            return 3
    finally:
        conn.close()

    print(f"Database dibuat: {DB_PATH.relative_to(ROOT)}  ({len(df)} UMKM, {len(sektor)} sektor)")
    print(f"Cek mutu: {len(cek)} cek, {sum(c[1] for c in cek)} lulus")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
