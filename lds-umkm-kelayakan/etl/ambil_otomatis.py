"""Ambil data yang bisa ditarik otomatis lalu gabungkan ke berkas di data/masuk/.

Sumber otomatis:
  1. WebAPI BPS (butuh kunci, disimpan sebagai secret KUNCI_API) -> data/masuk/makro.csv
     Tabel yang ditarik diatur di konfigurasi/sumber_bps.json.
  2. Nager.Date hari libur Indonesia (tanpa kunci)               -> data/masuk/kalender.csv

Data yang TIDAK otomatis (OJK/BI terbit sebagai PDF/Excel bulanan) ditambahkan anggota ke
data/masuk/kredit_umkm.csv dan suku_bunga_kredit.csv. Lihat data/masuk/README.md.

Catatan jujur: format jawaban WebAPI BPS di sini mengikuti dokumentasi publiknya dan diuji dengan
contoh tiruan, belum dengan API langsung (jaringan pengembangan dibatasi). Jalankan sekali secara
manual (python etl/ambil_otomatis.py) dan cek hasilnya sebelum mengandalkan jadwal.

Pemakaian:
    python etl/ambil_otomatis.py            # BPS + kalender
    python etl/ambil_otomatis.py --tanpa-bps
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import sys
import urllib.error
import urllib.request
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from umum import BERKAS, DATA_MASUK, KONFIG  # noqa: E402

USER_AGENT = "lds-umkm-kelayakan/2.0 (proyek kuliah Lab Sains Data FEB UNDIP)"
BULAN = {"januari": 1, "februari": 2, "maret": 3, "april": 4, "mei": 5, "juni": 6, "juli": 7,
         "agustus": 8, "september": 9, "oktober": 10, "november": 11, "desember": 12}


def ambil_json(url: str):
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"HTTP {e.code} dari {url.split('/key/')[0]}") from e
    except urllib.error.URLError as e:
        raise RuntimeError(f"Gagal terhubung: {e.reason}") from e


def gabung_csv(nama: str, baris_baru: list[dict]) -> int:
    """Tambahkan baris ke data/masuk/<nama>; baris dengan kunci sama diganti nilai terbaru.
    Mengembalikan jumlah kunci yang benar-benar baru."""
    aturan = BERKAS[nama]
    path = DATA_MASUK / nama
    lama: dict[tuple, dict] = {}
    if path.exists():
        with path.open(encoding="utf-8", newline="") as f:
            for r in csv.DictReader(f):
                lama[tuple(r[k] for k in aturan["kunci"])] = r
    baru = 0
    for r in baris_baru:
        kunci = tuple(str(r[k]) for k in aturan["kunci"])
        if kunci not in lama:
            baru += 1
        lama[kunci] = {k: r.get(k, "") for k in aturan["kolom"]}
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=aturan["kolom"])
        w.writeheader()
        for k in sorted(lama):
            w.writerow(lama[k])
    return baru


# ---------- WebAPI BPS ----------
def urai_bps(data: dict, wilayah_label: str | None = None) -> list[tuple[str, float]]:
    """Ubah jawaban 'list/model/data' WebAPI BPS menjadi [(YYYY-MM, nilai)].
    Kunci datacontent = vervar + var + turvar + tahun + turtahun (digabung sebagai teks)."""
    if str(data.get("data-availability", "available")) != "available":
        raise RuntimeError(f"BPS: data tidak tersedia ({data.get('data-availability')})")
    var = data["var"][0]["val"]
    turvar = [t["val"] for t in data.get("turvar", [])] or [0]
    vervar = data.get("vervar", [])
    if wilayah_label:
        cocok = [v for v in vervar if str(v["label"]).strip().lower() == wilayah_label.lower()]
        vervar = cocok or vervar[:1]
    vervar = vervar[:1]
    hasil = []
    isi = data.get("datacontent", {})
    for vv in vervar:
        for th in data.get("tahun", []):
            for tt in data.get("turtahun", []):
                bulan = BULAN.get(str(tt["label"]).strip().lower())
                if bulan is None and str(tt["val"]).isdigit() and 1 <= int(tt["val"]) <= 12:
                    bulan = int(tt["val"])
                if bulan is None:
                    continue  # baris tahunan / triwulanan dilewati
                kunci = f"{vv['val']}{var}{turvar[0]}{th['val']}{tt['val']}"
                if kunci in isi and isi[kunci] not in (None, ""):
                    hasil.append((f"{int(th['label']):04d}-{bulan:02d}", float(isi[kunci])))
    return sorted(hasil)


def ambil_bps(kunci: str, ambil=ambil_json) -> int:
    konfig = json.loads((KONFIG / "sumber_bps.json").read_text(encoding="utf-8"))
    total = 0
    for t in konfig["tabel"]:
        if not str(t.get("var", "")).isdigit():
            print(f"BPS {t['indikator']}: var belum diisi di konfigurasi/sumber_bps.json, dilewati")
            continue
        url = (f"https://webapi.bps.go.id/v1/api/list/model/data/lang/ind/domain/{t['domain']}"
               f"/var/{t['var']}/key/{kunci}/")
        pasangan = urai_bps(ambil(url), t.get("wilayah_label"))
        sumber = f"WebAPI BPS var {t['var']} domain {t['domain']}"
        baru = gabung_csv("makro.csv", [
            {"periode": p, "indikator": t["indikator"], "nilai": f"{v:g}", "sumber": sumber}
            for p, v in pasangan])
        print(f"BPS {t['indikator']}: {len(pasangan)} bulan diterima, {baru} baru")
        total += baru
    return total


# ---------- Nager.Date ----------
def ambil_kalender(tahun: list[int], ambil=ambil_json) -> int:
    total = 0
    for th in tahun:
        data = ambil(f"https://date.nager.at/api/v3/PublicHolidays/{th}/ID")
        baru = gabung_csv("kalender.csv", [
            {"tanggal": d["date"], "nama_lokal": d["localName"], "sumber": "Nager.Date"} for d in data])
        print(f"kalender {th}: {len(data)} hari libur, {baru} baru")
        total += baru
    return total


def jalankan(pakai_bps: bool = True) -> tuple[int, list[str]]:
    """Dipanggil etl/perbarui.py. Mengembalikan (jumlah baris baru, daftar masalah)."""
    masalah, total = [], 0
    if pakai_bps:
        kunci = os.environ.get("KUNCI_API", "").strip()
        if not kunci:
            masalah.append("KUNCI_API belum diatur; data BPS tidak ditarik")
        else:
            try:
                total += ambil_bps(kunci)
            except (RuntimeError, KeyError, ValueError, IndexError) as e:
                masalah.append(f"BPS gagal: {e}")
    try:
        th = date.today().year
        total += ambil_kalender([th - 1, th, th + 1])
    except (RuntimeError, KeyError) as e:
        masalah.append(f"kalender gagal: {e}")
    return total, masalah


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--tanpa-bps", action="store_true")
    a = p.parse_args(argv)
    baru, masalah = jalankan(pakai_bps=not a.tanpa_bps)
    print(f"Total baris baru: {baru}")
    for m in masalah:
        print(f"PERHATIAN: {m}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
