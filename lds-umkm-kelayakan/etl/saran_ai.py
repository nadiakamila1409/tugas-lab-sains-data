"""Analitik preskriptif: AI membaca angka dari sistem lalu memutuskan sikap pembiayaan per sektor.

Alur:
  1. Ringkas angka hasil sistem (NPL sekarang, prediksi bulan depan, porsi dan pertumbuhan kredit,
     faktor diagnostik terkuat, mutu model) menjadi JSON.
  2. Kirim JSON + aturan ke model AI. AI hanya boleh memakai angka dari JSON itu.
  3. Jawaban diperiksa: setiap sektor harus ada, keputusan harus salah satu pilihan.
     Jika AI tidak tersedia atau jawabannya tidak lolos cek, dipakai aturan sederhana
     (ditandai sumber = "aturan cadangan") supaya dasbor tetap terisi.

Kunci AI disimpan sebagai secret KUNCI_AI (Google AI Studio / Gemini). Model bisa diganti lewat AI_MODEL.
"""
from __future__ import annotations

import json
import os
import urllib.error
import urllib.request

import pandas as pd

KEPUTUSAN = ["prioritas", "normal", "pantau", "tahan"]
MODEL_BAWAAN = "gemini-2.5-flash"

ATURAN_PROMPT = """Kamu membantu analis kredit di lembaga pembiayaan mikro memutuskan sikap pembiayaan UMKM
per sektor untuk bulan depan. Pakai HANYA angka di DATA. Jangan menambah angka atau fakta dari luar.

Pilihan keputusan per sektor:
- prioritas : risiko rendah dan kredit tumbuh; boleh ditambah penyalurannya
- normal    : lanjutkan seperti biasa
- pantau    : NPL naik atau mendekati batas; salurkan dengan seleksi lebih ketat
- tahan     : NPL diprediksi di atas batas waspada; tunda penambahan

Batas waspada NPL = {npl_waspada}%. Kenaikan NPL >= {npl_naik} poin dianggap memburuk.
Jika mutu model lebih buruk dari baseline, sebutkan bahwa prediksi kurang bisa diandalkan.

Jawab JSON saja dengan bentuk:
{{"ringkasan": "<2-3 kalimat untuk analis, sebut angka>",
  "sektor": [{{"sektor": "<nama persis dari DATA>", "keputusan": "<salah satu pilihan>",
              "alasan": "<1-2 kalimat, sebut angka dari DATA>",
              "angka_dipakai": ["<angka yang dikutip, mis. NPL prediksi 4,8%>"]}}],
  "tidak_didukung_data": ["<hal yang ingin disarankan tetapi tidak ada angkanya>"]}}

DATA:
{data}
"""


def ringkas(prediksi: pd.DataFrame, deskriptif: pd.DataFrame, korelasi: pd.DataFrame,
            evaluasi: pd.DataFrame) -> dict:
    sektor = []
    for _, p in prediksi.iterrows():
        d = deskriptif[(deskriptif["sektor"] == p["sektor"]) & (deskriptif["wilayah"] == p["wilayah"])]
        k = korelasi[(korelasi["sektor"] == p["sektor"]) & (korelasi["wilayah"] == p["wilayah"])]
        terkuat = None
        if not k.empty:
            r = k.loc[k["korelasi"].abs().idxmax()]
            terkuat = {"faktor": r["label"], "korelasi": float(r["korelasi"])}
        sektor.append({
            "sektor": p["sektor"], "wilayah": p["wilayah"],
            "npl_sekarang": round(float(p["npl_persen"]), 2), "periode_sekarang": p["periode"],
            "npl_prediksi_bulan_depan": round(float(p["npl_prediksi"]), 2),
            "porsi_kredit_persen": _angka(d, "porsi_kredit_persen"),
            "tumbuh_kredit_setahun_persen": _angka(d, "tumbuh_setahun_persen"),
            "faktor_diagnostik_terkuat": terkuat,
        })
    mutu = None
    if not evaluasi.empty:
        e = evaluasi.iloc[-1]
        mutu = {"periode": e["periode_dievaluasi"], "mae_model": float(e["mae_model"]),
                "mae_baseline": float(e["mae_baseline"])}
    return {"sektor": sektor, "mutu_model_terakhir": mutu}


def _angka(df: pd.DataFrame, kol: str):
    if df.empty or pd.isna(df.iloc[0][kol]):
        return None
    return round(float(df.iloc[0][kol]), 2)


def panggil_gemini(prompt: str, kunci: str, model: str) -> str:
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    body = {"contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"temperature": 0.2, "responseMimeType": "application/json"}}
    req = urllib.request.Request(url, data=json.dumps(body).encode(), method="POST",
                                 headers={"Content-Type": "application/json", "x-goog-api-key": kunci})
    try:
        with urllib.request.urlopen(req, timeout=120) as resp:
            out = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"AI menjawab HTTP {e.code}") from e
    except urllib.error.URLError as e:
        raise RuntimeError(f"AI tidak bisa dihubungi: {e.reason}") from e
    return out["candidates"][0]["content"]["parts"][0]["text"]


def periksa(jawab: dict, data: dict) -> list[str]:
    masalah = []
    nama = {s["sektor"] for s in data["sektor"]}
    dapat = {s.get("sektor") for s in jawab.get("sektor", [])}
    if nama - dapat:
        masalah.append(f"sektor tidak dijawab: {sorted(nama - dapat)}")
    for s in jawab.get("sektor", []):
        if s.get("keputusan") not in KEPUTUSAN:
            masalah.append(f"keputusan tidak valid untuk {s.get('sektor')}: {s.get('keputusan')}")
    if not jawab.get("ringkasan"):
        masalah.append("ringkasan kosong")
    return masalah


def aturan_cadangan(data: dict, param: dict[str, float]) -> dict:
    hasil = []
    for s in data["sektor"]:
        now, pred = s["npl_sekarang"], s["npl_prediksi_bulan_depan"]
        tumbuh = s["tumbuh_kredit_setahun_persen"]
        if pred > param["npl_waspada"]:
            kep = "tahan"
        elif (pred - now >= param["npl_naik_waspada"] or now > param["npl_waspada"]
              or pred >= 0.9 * param["npl_waspada"]):
            kep = "pantau"
        elif pred < param["npl_waspada"] / 2 and (tumbuh is None or tumbuh > 0):
            kep = "prioritas"
        else:
            kep = "normal"
        hasil.append({"sektor": s["sektor"], "keputusan": kep,
                      "alasan": f"NPL {now:.2f}% sekarang, prediksi {pred:.2f}% bulan depan "
                                f"(batas waspada {param['npl_waspada']:.1f}%).",
                      "angka_dipakai": [f"NPL {now:.2f}%", f"prediksi {pred:.2f}%"]})
    return {"ringkasan": "Saran dibuat dengan aturan cadangan karena AI tidak tersedia.",
            "sektor": hasil, "tidak_didukung_data": []}


def buat_saran(data: dict, param: dict[str, float]) -> tuple[dict, str]:
    """Mengembalikan (saran, sumber). sumber = nama model AI atau 'aturan cadangan (...)'."""
    kunci = os.environ.get("KUNCI_AI", "").strip()
    model = os.environ.get("AI_MODEL", MODEL_BAWAAN).strip() or MODEL_BAWAAN
    if not kunci:
        return aturan_cadangan(data, param), "aturan cadangan (KUNCI_AI belum diatur)"
    prompt = ATURAN_PROMPT.format(npl_waspada=param["npl_waspada"], npl_naik=param["npl_naik_waspada"],
                                  data=json.dumps(data, ensure_ascii=False, indent=1))
    try:
        jawab = json.loads(panggil_gemini(prompt, kunci, model))
    except (RuntimeError, json.JSONDecodeError, KeyError, IndexError) as e:
        return aturan_cadangan(data, param), f"aturan cadangan (AI gagal: {e})"
    masalah = periksa(jawab, data)
    if masalah:
        return aturan_cadangan(data, param), f"aturan cadangan (jawaban AI ditolak: {'; '.join(masalah)})"
    return jawab, model
