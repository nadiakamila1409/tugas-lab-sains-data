"""Lokasi berkas dan fungsi kecil yang dipakai bersama oleh skrip Tugas Besar."""
from __future__ import annotations

import csv
import os
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# Mode uji: semua masukan/keluaran dialihkan ke tests/ supaya data palsu tidak tercampur data asli.
UJI_DIR = ROOT / "tests" / "keluaran_uji"
if "--data-uji" in sys.argv or "--uji" in sys.argv:
    os.environ.setdefault("DATA_MASUK", str(ROOT / "tests" / "data_uji"))
    for _k, _sub in {"DB_BULANAN": "kredit_uji.db", "LOG_DIR": "log", "MODEL_DIR": "model", "HASIL_DIR": "hasil"}.items():
        os.environ.setdefault(_k, str(UJI_DIR / _sub))
# DATA_MASUK bisa diganti lewat variabel lingkungan (dipakai tes dengan data uji).
DATA_MASUK = Path(os.environ.get("DATA_MASUK", ROOT / "data" / "masuk"))
DB_PATH = Path(os.environ.get("DB_BULANAN", ROOT / "db" / "kredit_bulanan.db"))
KONFIG = ROOT / "konfigurasi"
LOG_DIR = Path(os.environ.get("LOG_DIR", ROOT / "log"))
MODEL_DIR = Path(os.environ.get("MODEL_DIR", ROOT / "model"))
HASIL_DIR = Path(os.environ.get("HASIL_DIR", ROOT / "hasil"))
SCHEMA = ROOT / "schema" / "10_bulanan.sql"

WIB = timezone(timedelta(hours=7))

# Kolom wajib tiap berkas di data/masuk/ dan kunci uniknya.
BERKAS = {
    "kredit_umkm.csv": {
        "kolom": ["periode", "wilayah", "sektor", "baki_debet_miliar", "npl_persen", "sumber"],
        "kunci": ["periode", "wilayah", "sektor"],
        "angka": ["baki_debet_miliar", "npl_persen"],
        "wajib_isi": ["periode", "wilayah", "sektor", "baki_debet_miliar", "sumber"],
    },
    "suku_bunga_kredit.csv": {
        "kolom": ["periode", "sektor", "bunga_persen", "sumber"],
        "kunci": ["periode", "sektor"],
        "angka": ["bunga_persen"],
        "wajib_isi": ["periode", "sektor", "bunga_persen", "sumber"],
    },
    "makro.csv": {
        "kolom": ["periode", "indikator", "nilai", "sumber"],
        "kunci": ["periode", "indikator"],
        "angka": ["nilai"],
        "wajib_isi": ["periode", "indikator", "nilai", "sumber"],
    },
    "harga_pangan.csv": {
        "kolom": ["tanggal", "komoditas", "harga_rp_kg", "sumber"],
        "kunci": ["tanggal", "komoditas"],
        "angka": ["harga_rp_kg"],
        "wajib_isi": ["tanggal", "komoditas", "harga_rp_kg", "sumber"],
    },
    "kalender.csv": {
        "kolom": ["tanggal", "nama_lokal", "sumber"],
        "kunci": ["tanggal", "nama_lokal"],
        "angka": [],
        "wajib_isi": ["tanggal", "nama_lokal", "sumber"],
    },
}


def sekarang_wib() -> datetime:
    return datetime.now(WIB)


def baca_param() -> dict[str, float]:
    with (KONFIG / "param_ambang.csv").open(encoding="utf-8", newline="") as f:
        return {r["nama"]: float(r["nilai"]) for r in csv.DictReader(f)}


def baca_param_lengkap() -> list[tuple[str, float, str]]:
    with (KONFIG / "param_ambang.csv").open(encoding="utf-8", newline="") as f:
        return [(r["nama"], float(r["nilai"]), r["keterangan"]) for r in csv.DictReader(f)]
