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
    buat_data_uji.buat(masuk, 26)
    assert perbarui.main(["--tanpa-ambil"]) == 0
    assert (lingkungan / "model" / "model_npl.json").exists()
    buat_data_uji.buat(masuk, 27)
    assert perbarui.main(["--tanpa-ambil"]) == 0
    ev = (lingkungan / "model" / "evaluasi-ulang.csv").read_text()
    assert "2025-03" in ev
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
    data = {"sektor": [{"sektor": "A", "npl_sekarang": 6.0, "npl_prediksi_bulan_depan": 6.5,
                        "tumbuh_kredit_setahun_persen": 1.0}]}
    assert saran_ai.periksa({"ringkasan": "x", "sektor": []}, data)
    param = {"npl_waspada": 5.0, "npl_naik_waspada": 0.3}
    assert saran_ai.aturan_cadangan(data, param)["sektor"][0]["keputusan"] == "tahan"


def test_saran_ai_diterima(monkeypatch):
    import saran_ai
    data = {"sektor": [{"sektor": "A", "npl_sekarang": 2.0, "npl_prediksi_bulan_depan": 2.1,
                        "tumbuh_kredit_setahun_persen": 5.0}]}
    jawab = {"ringkasan": "NPL A 2,1%.", "sektor": [{"sektor": "A", "keputusan": "normal",
             "alasan": "NPL 2,1%", "angka_dipakai": ["2,1%"]}], "tidak_didukung_data": []}
    monkeypatch.setenv("KUNCI_AI", "uji")
    monkeypatch.setattr(saran_ai, "panggil_gemini", lambda p, k, m: json.dumps(jawab))
    saran, sumber = saran_ai.buat_saran(data, {"npl_waspada": 5.0, "npl_naik_waspada": 0.3})
    assert sumber == saran_ai.MODEL_BAWAAN and saran["sektor"][0]["keputusan"] == "normal"
