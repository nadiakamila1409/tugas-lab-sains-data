"""Mengisi tabel data eksternal (kategori 2, 3, 4) di db/umkm.db.

Jalankan SETELAH python etl/build_db.py (build_db membuat ulang database dan mengosongkan tabel ini).

Pemakaian:
    python etl/fetch_external.py kalender --tahun 2025 2026
    python etl/fetch_external.py minat --artikel Lebaran Natal --mulai 2025-01-01 --selesai 2026-11-30
    python etl/fetch_external.py csv            # muat data/external/makro.csv dan harga_pangan.csv
    python etl/fetch_external.py semua          # ketiganya dengan nilai bawaan

Sumber:
    kalender : Nager.Date  https://date.nager.at/api/v3/PublicHolidays/{tahun}/ID   (tanpa API key)
    minat    : Wikimedia Pageviews REST API                                         (tanpa API key)
    csv      : BI-Rate, inflasi BPS, bunga KUR, harga PIHPS Nasional diunduh manual dari situs
               resminya lalu dirapikan ke format templat di data/external/ (lihat data/external/README.md)

Catatan: kode pengambil Nager.Date dan Wikimedia diuji dengan data tiruan, belum dengan API langsung
dari lingkungan pengembangan (jaringan dibatasi). Jalankan di laptop atau GitHub Actions.
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import sqlite3
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import date, datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DB_PATH = ROOT / "db" / "umkm.db"
EXT_DIR = ROOT / "data" / "external"
USER_AGENT = "lds-umkm-kelayakan/1.0 (proyek kuliah; kontak: isi-email-anda)"

INDIKATOR_VALID = {"bi_rate", "inflasi_yoy", "bunga_kur"}
RE_PERIODE = re.compile(r"^\d{4}-(0[1-9]|1[0-2])$")
RE_TANGGAL = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def _waktu() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def ambil_json(url: str):
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"HTTP {e.code} dari {url}") from e
    except urllib.error.URLError as e:
        raise RuntimeError(f"Gagal terhubung ke {url}: {e.reason}") from e


# ---------- kategori 4a: kalender ----------
def urai_kalender(data: list[dict]) -> list[tuple[str, str, str | None]]:
    hasil = []
    for item in data:
        tgl = str(item["date"])
        if not RE_TANGGAL.match(tgl):
            raise ValueError(f"Tanggal tidak valid: {tgl!r}")
        hasil.append((tgl, str(item["localName"]), item.get("name")))
    return hasil


def muat_kalender(conn: sqlite3.Connection, tahun: list[int], ambil=ambil_json) -> int:
    total = 0
    for th in tahun:
        url = f"https://date.nager.at/api/v3/PublicHolidays/{th}/ID"
        baris = urai_kalender(ambil(url))
        conn.executemany(
            "INSERT OR REPLACE INTO ref_kalender VALUES (?, ?, ?, 'Nager.Date', ?)",
            [(t, lokal, ing, _waktu()) for t, lokal, ing in baris])
        total += len(baris)
        print(f"kalender {th}: {len(baris)} hari libur")
    return total


# ---------- kategori 4b: minat publik ----------
def urai_pageviews(data: dict, artikel: str) -> list[tuple[str, str, int]]:
    hasil = []
    for item in data.get("items", []):
        ts = str(item["timestamp"])  # format YYYYMMDDHH
        tgl = f"{ts[0:4]}-{ts[4:6]}-{ts[6:8]}"
        hasil.append((tgl, artikel, int(item["views"])))
    return hasil


def muat_minat(conn: sqlite3.Connection, artikel: list[str], mulai: str, selesai: str,
               proyek: str = "id.wikipedia", ambil=ambil_json) -> int:
    total = 0
    awal = mulai.replace("-", "")
    akhir = selesai.replace("-", "")
    for judul in artikel:
        slug = urllib.parse.quote(judul.replace(" ", "_"), safe="")
        url = (f"https://wikimedia.org/api/rest_v1/metrics/pageviews/per-article/"
               f"{proyek}/all-access/user/{slug}/daily/{awal}/{akhir}")
        try:
            baris = urai_pageviews(ambil(url), judul)
        except RuntimeError as e:
            print(f"minat '{judul}': dilewati ({e})", file=sys.stderr)
            continue
        conn.executemany(
            "INSERT OR REPLACE INTO ref_minat_publik VALUES (?, ?, ?, ?, ?)",
            [(t, a, v, f"Wikimedia Pageviews ({proyek})", _waktu()) for t, a, v in baris])
        total += len(baris)
        print(f"minat '{judul}': {len(baris)} hari")
    return total


# ---------- kategori 2 dan 3: berkas CSV manual ----------
def muat_makro_csv(conn: sqlite3.Connection, path: Path) -> int:
    if not path.exists():
        print(f"{path.name}: tidak ada, dilewati")
        return 0
    n = 0
    with path.open(encoding="utf-8", newline="") as f:
        for no, r in enumerate(csv.DictReader(f), start=2):
            periode, ind = r["periode"].strip(), r["indikator"].strip()
            if not RE_PERIODE.match(periode):
                raise ValueError(f"{path.name} baris {no}: periode {periode!r} harus YYYY-MM")
            if ind not in INDIKATOR_VALID:
                raise ValueError(f"{path.name} baris {no}: indikator {ind!r} harus salah satu {sorted(INDIKATOR_VALID)}")
            nilai = float(r["nilai"])
            sumber = (r.get("sumber") or "").strip() or "unduhan manual"
            conn.execute("INSERT OR REPLACE INTO ref_makro VALUES (?, ?, ?, ?, ?)",
                         (periode, ind, nilai, sumber, _waktu()))
            n += 1
    print(f"{path.name}: {n} baris")
    return n


def muat_harga_csv(conn: sqlite3.Connection, path: Path) -> int:
    if not path.exists():
        print(f"{path.name}: tidak ada, dilewati")
        return 0
    n = 0
    with path.open(encoding="utf-8", newline="") as f:
        for no, r in enumerate(csv.DictReader(f), start=2):
            tgl = r["tanggal"].strip()
            if not RE_TANGGAL.match(tgl):
                raise ValueError(f"{path.name} baris {no}: tanggal {tgl!r} harus YYYY-MM-DD")
            harga = float(r["harga_rp_kg"])
            if harga <= 0:
                raise ValueError(f"{path.name} baris {no}: harga harus > 0")
            sumber = (r.get("sumber") or "").strip() or "PIHPS Nasional (unduhan manual)"
            conn.execute("INSERT OR REPLACE INTO ref_harga_pangan VALUES (?, ?, ?, ?, ?)",
                         (tgl, r["komoditas"].strip(), harga, sumber, _waktu()))
            n += 1
    print(f"{path.name}: {n} baris")
    return n


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="perintah", required=True)
    k = sub.add_parser("kalender")
    k.add_argument("--tahun", type=int, nargs="+", default=[date.today().year])
    m = sub.add_parser("minat")
    m.add_argument("--artikel", nargs="+", default=["Lebaran", "Natal", "Tahun_Baru"])
    m.add_argument("--mulai", default=f"{date.today().year - 1}-01-01")
    m.add_argument("--selesai", default=date.today().isoformat())
    m.add_argument("--proyek", default="id.wikipedia")
    sub.add_parser("csv")
    sub.add_parser("semua")
    a = p.parse_args(argv)

    if not DB_PATH.exists():
        print("Database belum ada. Jalankan dulu: python etl/build_db.py", file=sys.stderr)
        return 1
    conn = sqlite3.connect(DB_PATH)
    try:
        if a.perintah in ("kalender", "semua"):
            tahun = a.tahun if a.perintah == "kalender" else [date.today().year - 1, date.today().year]
            muat_kalender(conn, tahun)
        if a.perintah in ("minat", "semua"):
            if a.perintah == "minat":
                muat_minat(conn, a.artikel, a.mulai, a.selesai, a.proyek)
            else:
                muat_minat(conn, ["Lebaran", "Natal", "Tahun_Baru"],
                           f"{date.today().year - 1}-01-01", date.today().isoformat())
        if a.perintah in ("csv", "semua"):
            muat_makro_csv(conn, EXT_DIR / "makro.csv")
            muat_harga_csv(conn, EXT_DIR / "harga_pangan.csv")
        conn.commit()
    except (RuntimeError, ValueError, KeyError) as e:
        conn.rollback()
        print(f"Gagal: {e}", file=sys.stderr)
        return 2
    finally:
        conn.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
