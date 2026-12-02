"""Menjalankan semua sql/q*.sql terhadap db/umkm.db dan menyimpan hasilnya.

Pemakaian: python etl/jalankan_query.py
Keluaran: sql/hasil/<nama_query>.csv dan ringkasan di layar.
"""
from __future__ import annotations

import sqlite3
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DB_PATH = ROOT / "db" / "umkm.db"
SQL_DIR = ROOT / "sql"
HASIL_DIR = SQL_DIR / "hasil"


def main() -> int:
    if not DB_PATH.exists():
        print("Database belum ada. Jalankan dulu: python etl/build_db.py", file=sys.stderr)
        return 1
    HASIL_DIR.mkdir(exist_ok=True)
    berkas = sorted(SQL_DIR.glob("q[0-9][0-9]_*.sql"))
    if not berkas:
        print("Tidak ada berkas query.", file=sys.stderr)
        return 1
    pd.set_option("display.width", 200)
    pd.set_option("display.max_columns", 30)
    conn = sqlite3.connect(DB_PATH)
    try:
        for f in berkas:
            df = pd.read_sql_query(f.read_text(encoding="utf-8"), conn)
            df.to_csv(HASIL_DIR / f"{f.stem}.csv", index=False)
            print(f"\n=== {f.stem} ({len(df)} baris) ===")
            print(df.to_string(index=False))
    finally:
        conn.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
