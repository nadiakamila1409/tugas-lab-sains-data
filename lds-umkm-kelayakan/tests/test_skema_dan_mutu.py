"""Unit test untuk validasi skema dan mutu data kredit UMKM (BI SEKI Tabel I.16).

Pengujian ini menggunakan data sintetis di memori (DataFrame pandas) sehingga
aman dijalankan tanpa mengubah folder data/, hasil/, maupun log/.
"""

import pandas as pd
import pytest

KOLOM_WAJIB = ["periode", "sektor", "baki_debet"]
PERIODE_AWAL = "2016-06"


def cek_skema_dan_mutu(df: pd.DataFrame) -> list[str]:
    """Memvalidasi kolom wajib, format periode, duplikat, null, dan nilai."""
    masalah: list[str] = []

    # 1. Cek kolom wajib
    kolom_kurang = [k for k in KOLOM_WAJIB if k not in df.columns]
    if kolom_kurang:
        masalah.append(f"Kolom wajib hilang: {kolom_kurang}")
        return masalah

    # 2. Cek tabel kosong
    if df.empty:
        masalah.append("Dataset kosong.")
        return masalah

    # 3. Cek nilai null pada kolom wajib
    for k in KOLOM_WAJIB:
        jml_null = int(df[k].isna().sum())
        if jml_null > 0:
            masalah.append(f"Ditemukan {jml_null} nilai null pada kolom '{k}'.")

    # 4. Cek format periode (YYYY-MM) dan batas awal Juni 2016
    periode_str = df["periode"].dropna().astype(str).str.slice(0, 7)
    format_invalid = ~periode_str.str.match(r"^\d{4}-(0[1-9]|1[0-2])$")
    if format_invalid.any():
        masalah.append(f"Format periode tidak valid pada {int(format_invalid.sum())} baris.")
    if (periode_str < PERIODE_AWAL).any():
        masalah.append(f"Ditemukan periode sebelum {PERIODE_AWAL}.")

    # 5. Cek duplikat kombinasi (periode, sektor)
    jml_dup = int(df.duplicated(subset=["periode", "sektor"]).sum())
    if jml_dup > 0:
        masalah.append(f"Ditemukan {jml_dup} baris duplikat (periode, sektor).")

    # 6. Cek nilai baki debet negatif
    baki_num = pd.to_numeric(df["baki_debet"], errors="coerce")
    if (baki_num < 0).any():
        masalah.append("Ditemukan nilai baki_debet negatif.")

    return masalah


@pytest.fixture
def data_valid() -> pd.DataFrame:
    return pd.DataFrame(
        [
            {"periode": "2026-01", "sektor": "Pertanian", "baki_debet": 150000.0},
            {"periode": "2026-01", "sektor": "Perdagangan", "baki_debet": 420000.0},
            {"periode": "2026-02", "sektor": "Pertanian", "baki_debet": 152500.0},
            {"periode": "2026-02", "sektor": "Perdagangan", "baki_debet": 425000.0},
        ]
    )


def test_data_valid_lolos(data_valid: pd.DataFrame) -> None:
    assert cek_skema_dan_mutu(data_valid) == []


def test_kolom_wajib_hilang(data_valid: pd.DataFrame) -> None:
    df = data_valid.drop(columns=["baki_debet"])
    masalah = cek_skema_dan_mutu(df)
    assert any("Kolom wajib hilang" in m for m in masalah)


def test_dataset_kosong() -> None:
    df = pd.DataFrame(columns=KOLOM_WAJIB)
    assert "Dataset kosong." in cek_skema_dan_mutu(df)


def test_deteksi_null_dan_negatif(data_valid: pd.DataFrame) -> None:
    df = data_valid.copy()
    df.loc[0, "baki_debet"] = None
    df.loc[1, "baki_debet"] = -500.0
    masalah = cek_skema_dan_mutu(df)
    assert any("null" in m for m in masalah)
    assert any("negatif" in m for m in masalah)


def test_deteksi_duplikat(data_valid: pd.DataFrame) -> None:
    df = pd.concat([data_valid, data_valid.iloc[[0]]], ignore_index=True)
    masalah = cek_skema_dan_mutu(df)
    assert any("duplikat" in m for m in masalah)


def test_deteksi_periode_sebelum_juni_2016(data_valid: pd.DataFrame) -> None:
    df = data_valid.copy()
    df.loc[0, "periode"] = "2016-05"
    masalah = cek_skema_dan_mutu(df)
    assert any("sebelum 2016-06" in m for m in masalah)


def test_deteksi_format_periode_salah(data_valid: pd.DataFrame) -> None:
    df = data_valid.copy()
    df.loc[0, "periode"] = "2026-13"
    masalah = cek_skema_dan_mutu(df)
    assert any("Format periode tidak valid" in m for m in masalah)
