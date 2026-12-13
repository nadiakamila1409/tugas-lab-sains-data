"""Cek mutu otomatis untuk berkas di data/masuk/ (Butir 3a).

Pola sama dengan etl/quality_checks.py Tugas-2:
- cek KERAS: bila gagal, pemuatan dihentikan dan PERINGATAN ditulis di log/pembaruan.md
- cek INFORMASI: selalu lulus, tetapi dicatat agar penanggung jawab data bisa memeriksa

Ambang (baris ganda, persen kosong, lonjakan) dibaca dari konfigurasi/param_ambang.csv.
"""
from __future__ import annotations

import re

import pandas as pd

from umum import BERKAS

RE_PERIODE = re.compile(r"^\d{4}-(0[1-9]|1[0-2])$")
RE_TANGGAL = re.compile(r"^\d{4}-(0[1-9]|1[0-2])-(0[1-9]|[12]\d|3[01])$")
INDIKATOR_VALID = {"bi_rate", "inflasi_yoy", "bunga_kur", "bunga_modal_kerja", "bunga_investasi"}


class HasilCek:
    def __init__(self) -> None:
        self.baris: list[tuple[str, int, str, str]] = []

    def catat(self, nama: str, lulus: bool, nilai, catatan: str = "") -> None:
        self.baris.append((nama, int(bool(lulus)), str(nilai), catatan))

    @property
    def gagal(self) -> list[tuple[str, int, str, str]]:
        return [b for b in self.baris if b[1] == 0]


def cek_berkas(nama: str, df: pd.DataFrame, param: dict[str, float], hasil: HasilCek) -> None:
    aturan = BERKAS[nama]
    pfx = nama.removesuffix(".csv")

    hilang = [k for k in aturan["kolom"] if k not in df.columns]
    hasil.catat(f"{pfx}:kolom_lengkap", not hilang, len(df.columns), f"hilang: {hilang}" if hilang else "")
    if hilang or df.empty:
        if df.empty:
            hasil.catat(f"{pfx}:jumlah_baris_info", True, 0, "berkas masih kosong")
        return

    # Nilai kosong pada kolom wajib (dalam persen sel)
    wajib = df[aturan["wajib_isi"]].replace("", pd.NA)
    n_kosong = int(wajib.isna().sum().sum())
    persen = 100 * n_kosong / wajib.size
    hasil.catat(f"{pfx}:nilai_kosong", persen <= param["kosong_maks_persen"], f"{persen:.2f}%",
                f"{n_kosong} sel kosong; batas {param['kosong_maks_persen']}%")

    # Baris ganda menurut kunci
    n_ganda = int(df.duplicated(subset=aturan["kunci"]).sum())
    hasil.catat(f"{pfx}:baris_ganda", n_ganda <= param["ganda_maks"], n_ganda,
                f"kunci {'+'.join(aturan['kunci'])}; batas {int(param['ganda_maks'])}")

    # Angka harus bisa dibaca sebagai angka
    for kol in aturan["angka"]:
        isi = df[kol].replace("", pd.NA).dropna()
        salah = int(pd.to_numeric(isi, errors="coerce").isna().sum())
        hasil.catat(f"{pfx}:{kol}_bertipe_angka", salah == 0, salah, "sel yang bukan angka")

    # Format waktu
    if "periode" in df.columns:
        salah = int((~df["periode"].astype(str).str.match(RE_PERIODE)).sum())
        hasil.catat(f"{pfx}:format_periode", salah == 0, salah, "periode harus YYYY-MM")
    if "tanggal" in df.columns:
        salah = int((~df["tanggal"].astype(str).str.match(RE_TANGGAL)).sum())
        hasil.catat(f"{pfx}:format_tanggal", salah == 0, salah, "tanggal harus YYYY-MM-DD")

    # Aturan khusus tiap berkas
    num = lambda k: pd.to_numeric(df[k], errors="coerce")  # noqa: E731
    if nama == "kredit_umkm.csv":
        npl = num("npl_persen")
        salah = int(((npl < 0) | (npl > 100)).sum())
        hasil.catat(f"{pfx}:npl_0_100", salah == 0, salah, "NPL harus 0-100 persen")
        salah = int((num("baki_debet_miliar") <= 0).sum())
        hasil.catat(f"{pfx}:baki_debet_positif", salah == 0, salah, "baki debet harus > 0")
        _cek_lonjakan(df, param, hasil, pfx)
        _cek_bulan_bolong(df, hasil, pfx)
    elif nama == "makro.csv":
        aneh = sorted(set(df["indikator"]) - INDIKATOR_VALID)
        hasil.catat(f"{pfx}:indikator_valid", not aneh, len(aneh), f"tidak dikenal: {aneh}")
    elif nama == "suku_bunga_kredit.csv":
        b = num("bunga_persen")
        salah = int(((b < 0) | (b > 100)).sum())
        hasil.catat(f"{pfx}:bunga_0_100", salah == 0, salah, "bunga harus 0-100 persen")
    elif nama == "harga_pangan.csv":
        salah = int((num("harga_rp_kg") <= 0).sum())
        hasil.catat(f"{pfx}:harga_positif", salah == 0, salah, "harga harus > 0")

    hasil.catat(f"{pfx}:jumlah_baris_info", True, len(df), "")


def _cek_lonjakan(df: pd.DataFrame, param: dict[str, float], hasil: HasilCek, pfx: str) -> None:
    d = df.copy()
    d["baki"] = pd.to_numeric(d["baki_debet_miliar"], errors="coerce")
    d = d.sort_values("periode")
    d["ubah"] = d.groupby(["wilayah", "sektor"])["baki"].pct_change() * 100
    lonjak = d[d["ubah"].abs() > param["lonjakan_baki_persen"]]
    contoh = "; ".join(f"{r.sektor} {r.periode} ({r.ubah:+.0f}%)" for r in lonjak.head(3).itertuples())
    hasil.catat(f"{pfx}:lonjakan_baki_info", True, len(lonjak),
                f"perubahan bulanan > {param['lonjakan_baki_persen']}% (cek salah ketik/satuan). {contoh}")


def _cek_bulan_bolong(df: pd.DataFrame, hasil: HasilCek, pfx: str) -> None:
    per = pd.PeriodIndex(sorted(set(df["periode"].astype(str))), freq="M")
    if len(per) < 2:
        return
    lengkap = pd.period_range(per.min(), per.max(), freq="M")
    bolong = sorted(set(lengkap) - set(per))
    hasil.catat(f"{pfx}:bulan_bolong_info", True, len(bolong),
                f"bulan tanpa data: {[str(p) for p in bolong[:6]]}" if bolong else "deret bulan lengkap")


def jalankan(berkas: dict[str, pd.DataFrame], param: dict[str, float]) -> HasilCek:
    hasil = HasilCek()
    for nama, df in berkas.items():
        cek_berkas(nama, df, param, hasil)
    return hasil
