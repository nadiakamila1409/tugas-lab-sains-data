"""Ambil data yang bisa ditarik otomatis lalu gabungkan ke berkas di data/masuk/.

Sumber otomatis:
  1. Bank Indonesia SEKI (tanpa kunci): Tabel I.16 kredit UMKM per sektor -> data/masuk/kredit_umkm.csv,
     Tabel I.26 suku bunga kredit bank umum dan I.25.A BI-Rate            -> data/masuk/makro.csv
  2. WebAPI BPS (butuh kunci, disimpan sebagai secret KUNCI_API)          -> data/masuk/makro.csv (inflasi)
     Tabel yang ditarik diatur di konfigurasi/sumber_bps.json.
  3. Nager.Date hari libur Indonesia (tanpa kunci)                         -> data/masuk/kalender.csv

Kalau situs BI menolak unduhan otomatis, unduh file Excel-nya lewat browser lalu jalankan:
    python etl/ambil_otomatis.py --dari-file TABEL1_16.xls TABEL1_26.xls TABEL1_25_1.xls

Catatan jujur: unduhan otomatis dari bi.go.id dan format jawaban WebAPI BPS di sini mengikuti dokumentasi publiknya dan diuji dengan
contoh tiruan, belum dengan API langsung (jaringan pengembangan dibatasi). Jalankan sekali secara
manual (python etl/ambil_otomatis.py) dan cek hasilnya sebelum mengandalkan jadwal.

Pemakaian:
    python etl/ambil_otomatis.py            # BPS + kalender
    python etl/ambil_otomatis.py --tanpa-bps
    python etl/ambil_otomatis.py --dari-file TABEL1_16.xls TABEL1_26.xls TABEL1_25_1.xls
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import sys
import urllib.error
import urllib.request
import tempfile
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bi_seki  # noqa: E402
from umum import BERKAS, DATA_MASUK, KONFIG, sekarang_wib  # noqa: E402

USER_AGENT = "lds-umkm-kelayakan/2.0 (proyek kuliah Lab Sains Data FEB UNDIP)"
PERIODE_MULAI = "2010-01"  # data makro sebelum ini tidak dipakai model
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


# ---------- Bank Indonesia SEKI ----------
def unduh(url: str) -> Path:
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 " + USER_AGENT})
    try:
        with urllib.request.urlopen(req, timeout=120) as resp:
            isi = resp.read()
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"HTTP {e.code} dari {url}") from e
    except urllib.error.URLError as e:
        raise RuntimeError(f"Gagal terhubung ke {url}: {e.reason}") from e
    if not isi.startswith(b"\xd0\xcf\x11\xe0") and not isi.startswith(b"PK"):
        raise RuntimeError(f"{url} tidak mengembalikan file Excel (mungkin diblokir)")
    f = tempfile.NamedTemporaryFile(suffix=".xls", delete=False)
    f.write(isi)
    f.close()
    return Path(f.name)


def muat_bi(berkas: dict[str, Path]) -> int:
    """berkas: {'TABEL1_16': path, 'TABEL1_26': path, 'TABEL1_25_1': path} (boleh sebagian)."""
    tgl = sekarang_wib().strftime("%Y-%m-%d")
    total = 0
    if "TABEL1_16" in berkas:
        k = bi_seki.kredit_umkm(berkas["TABEL1_16"])
        sumber = f"BI SEKI Tabel I.16 Posisi Kredit UMKM Bank Umum (diunduh {tgl})"
        baru = gabung_csv("kredit_umkm.csv", [
            {"periode": r.periode, "wilayah": "Indonesia", "sektor": r.sektor,
             "baki_debet_miliar": f"{r.baki_debet_miliar:.2f}", "npl_persen": "", "sumber": sumber}
            for r in k.itertuples()])
        print(f"BI I.16 kredit UMKM: {len(k)} baris s.d. {k['periode'].max()}, {baru} baru")
        total += baru
    for kode, fungsi, nama in [("TABEL1_26", bi_seki.bunga_kredit_bank_umum, "I.26 suku bunga kredit bank umum"),
                               ("TABEL1_25_1", bi_seki.bi_rate, "I.25.A BI-Rate (Policy Rate)")]:
        if kode not in berkas:
            continue
        d = fungsi(berkas[kode])
        d = d[d["periode"] >= PERIODE_MULAI]
        sumber = f"BI SEKI Tabel {nama.split()[0]} (diunduh {tgl})"
        baru = gabung_csv("makro.csv", [
            {"periode": r.periode, "indikator": r.indikator, "nilai": f"{r.nilai:g}", "sumber": sumber}
            for r in d.itertuples()])
        print(f"BI {nama}: {len(d)} baris s.d. {d['periode'].max()}, {baru} baru")
        total += baru
    return total


def ambil_bi() -> int:
    berkas = {}
    try:
        for kode in ("TABEL1_16", "TABEL1_26", "TABEL1_25_1"):
            berkas[kode] = unduh(bi_seki.URL.format(kode))
        return muat_bi(berkas)
    finally:
        for p in berkas.values():
            p.unlink(missing_ok=True)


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
    try:
        total += ambil_bi()
    except (RuntimeError, ValueError, KeyError) as e:
        masalah.append(f"BI SEKI gagal diunduh otomatis: {e}")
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
    p.add_argument("--dari-file", nargs="+", metavar="XLS",
                   help="muat tabel SEKI dari file yang sudah diunduh (nama file harus diawali TABEL1_16/TABEL1_26/TABEL1_25_1)")
    a = p.parse_args(argv)
    if a.dari_file:
        berkas = {}
        for f in a.dari_file:
            nama = Path(f).name.upper()
            for kode in ("TABEL1_25_1", "TABEL1_16", "TABEL1_26"):
                if nama.startswith(kode):
                    berkas[kode] = Path(f)
                    break
            else:
                print(f"Dilewati (nama tidak dikenal): {f}", file=sys.stderr)
        print(f"Total baris baru: {muat_bi(berkas)}")
        return 0
    baru, masalah = jalankan(pakai_bps=not a.tanpa_bps)
    print(f"Total baris baru: {baru}")
    for m in masalah:
        print(f"PERHATIAN: {m}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
