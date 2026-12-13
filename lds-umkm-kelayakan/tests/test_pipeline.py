"""Tes otomatis: python -m pytest tests -q  (memakai DATA UJI PALSU di folder sementara)."""
from __future__ import annotations

import importlib
import json
import os
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "etl"))
sys.path.insert(0, str(ROOT / "tests"))


@pytest.fixture()
def lingkungan(tmp_path, monkeypatch):
    for k, sub in {"DATA_MASUK": "masuk", "DB_BULANAN": "db.db", "LOG_DIR": "log",
                   "MODEL_DIR": "model", "HASIL_DIR": "hasil"}.items():
        monkeypatch.setenv(k, str(tmp_path / sub))
    monkeypatch.delenv("KUNCI_AI", raising=False)
    import umum
    importlib.reload(umum)
    for m in ["ambil_otomatis", "perbarui"]:
        if m in sys.modules:
            importlib.reload(sys.modules[m])
    return tmp_path


def test_siklus_lengkap_dan_peringatan(lingkungan):
    import buat_data_uji
    import perbarui
    importlib.reload(perbarui)
    masuk = lingkungan / "masuk"
    buat_data_uji.buat(masuk, 36)
    assert perbarui.main(["--tanpa-ambil"]) == 0
    assert (lingkungan / "model" / "model_kredit.json").exists()
    buat_data_uji.buat(masuk, 39)  # 2025-01 bulan putus: 2025-01 dan 2025-02 tidak bisa dievaluasi
    assert perbarui.main(["--tanpa-ambil"]) == 0
    ev = (lingkungan / "model" / "evaluasi-ulang.csv").read_text()
    assert "2025-03" in ev and "2025-01" not in ev
    saran = json.loads((lingkungan / "hasil" / "saran_ai.json").read_text())
    assert saran["sumber"].startswith("aturan cadangan")
    assert len(saran["saran"]["sektor"]) == 4
    # baris ganda -> PERINGATAN, kode 3
    with (masuk / "kredit_umkm.csv").open("a") as f:
        f.write((masuk / "kredit_umkm.csv").read_text().splitlines()[-1] + "\n")
    assert perbarui.main(["--tanpa-ambil"]) == 3
    log = (lingkungan / "log" / "pembaruan.md").read_text()
    assert "PERINGATAN" in log and log.count("| OK") == 2


def test_urai_bps_dan_gabung(lingkungan):
    import ambil_otomatis
    importlib.reload(ambil_otomatis)
    contoh = {
        "data-availability": "available", "var": [{"val": 1708, "label": "Inflasi"}],
        "turvar": [{"val": 0, "label": "Tidak ada"}], "vervar": [{"val": 9999, "label": "INDONESIA"}],
        "tahun": [{"val": 125, "label": "2025"}],
        "turtahun": [{"val": 1, "label": "Januari"}, {"val": 2, "label": "Februari"}, {"val": 13, "label": "Tahunan"}],
        "datacontent": {"9999170801251": 0.76, "9999170801252": -0.09, "99991708012513": 1.5},
    }
    hasil = ambil_otomatis.urai_bps(contoh, "Indonesia")
    assert hasil == [("2025-01", 0.76), ("2025-02", -0.09)]
    (lingkungan / "masuk").mkdir()
    baris = [{"periode": p, "indikator": "inflasi_yoy", "nilai": v, "sumber": "uji"} for p, v in hasil]
    assert ambil_otomatis.gabung_csv("makro.csv", baris) == 2
    assert ambil_otomatis.gabung_csv("makro.csv", baris) == 0  # tidak dobel


def test_saran_ai_ditolak_bila_sektor_hilang():
    import saran_ai
    data = {"sektor": [{"sektor": "A", "prediksi_tumbuh_bulan_depan_persen": -2.0,
                        "tumbuh_setahun_persen": 1.0}]}
    assert saran_ai.periksa({"ringkasan": "x", "sektor": []}, data)
    param = {"tumbuh_prioritas": 1.0, "tumbuh_tahan": -1.0}
    assert saran_ai.aturan_cadangan(data, param)["sektor"][0]["keputusan"] == "tahan"


def test_saran_ai_diterima(monkeypatch):
    import saran_ai
    data = {"sektor": [{"sektor": "A", "prediksi_tumbuh_bulan_depan_persen": 0.5,
                        "tumbuh_setahun_persen": 5.0}]}
    jawab = {"ringkasan": "NPL A 2,1%.", "sektor": [{"sektor": "A", "keputusan": "normal",
             "alasan": "NPL 2,1%", "angka_dipakai": ["2,1%"]}], "tidak_didukung_data": []}
    monkeypatch.setenv("KUNCI_AI", "uji")
    monkeypatch.setattr(saran_ai, "panggil_gemini", lambda p, k, m: json.dumps(jawab))
    saran, sumber = saran_ai.buat_saran(data, {"tumbuh_prioritas": 1.0, "tumbuh_tahan": -1.0})
    assert sumber == saran_ai.MODEL_BAWAAN and saran["sektor"][0]["keputusan"] == "normal"


def test_baca_tabel_bi_seki(tmp_path):
    """Tabel tiruan berformat SEKI: tahun hanya di kolom terakhir, dua sheet (lama dan baru)."""
    import bi_seki
    import pandas as pd
    def sheet(bulan, tahun_akhir, nilai):
        kepala = [None, None, "KETERANGAN"] + [None] * len(bulan)
        kepala[-1] = tahun_akhir
        return pd.DataFrame([
            ["I.16 POSISI KREDIT UMKM"] + [None] * (2 + len(bulan)),
            kepala,
            [None, None, None] + bulan,
            [1, None, "UMKM"] + [None] * len(bulan),
            [2, None, "Lapangan Usaha"] + [sum(nilai)] * len(bulan),
            [3, None, "Industri Pengolahan"] + nilai,
            [4, None, "Jenis Penggunaan"] + [None] * len(bulan),
        ])
    path = tmp_path / "TABEL1_16.xls.xlsx"
    with pd.ExcelWriter(path) as w:
        sheet(["Jul", "Aug", "Sep", "Oct", "Nov", "Dec", "Jan"], 2025, [5.0, 6.0, 7.0, 8.0, 10.0, 11.0, 12.0]
              ).to_excel(w, sheet_name="lama", header=False, index=False)
        sheet(["Jan", "Feb", "Mar", "Apr", "Mei", "Jun"], 2025, [12.5, 13.0, 13.5, 14.0, 14.5, 15.0]
              ).to_excel(w, sheet_name="baru", header=False, index=False)
    k = bi_seki.kredit_umkm(path)
    assert k["periode"].tolist()[:3] == ["2024-07", "2024-08", "2024-09"]
    assert k["periode"].tolist()[-1] == "2025-06"
    assert k.loc[k["periode"] == "2025-01", "baki_debet_miliar"].item() == 12.5  # sheet baru menimpa
