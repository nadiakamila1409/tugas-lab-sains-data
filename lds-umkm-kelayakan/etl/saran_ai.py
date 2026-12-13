"""Analitik preskriptif: AI membaca angka dari sistem lalu memutuskan sikap penyaluran kredit per sektor.

Alur:
  1. Ringkas angka hasil sistem (posisi dan porsi kredit, pertumbuhan bulan ini dan setahun, prediksi
     pertumbuhan bulan depan, faktor diagnostik terkuat, mutu model) menjadi JSON.
  2. Kirim JSON + aturan ke model AI. AI hanya boleh memakai angka dari JSON itu.
  3. Jawaban diperiksa: setiap sektor harus ada, keputusan harus salah satu pilihan.
     Jika AI tidak tersedia atau jawabannya tidak lolos cek, dipakai aturan sederhana
     (ditandai sumber = "aturan cadangan") supaya dasbor tetap terisi.

Kunci AI disimpan sebagai secret KUNCI_AI (Google AI Studio / Gemini). Model bisa diganti lewat AI_MODEL;
bila model itu tidak ditemukan (HTTP 404), model di MODEL_CADANGAN dicoba berurutan.
"""
from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request

import pandas as pd

KEPUTUSAN = ["prioritas", "normal", "pantau", "tahan"]
# Dicoba berurutan; nama model Gemini berganti dari waktu ke waktu, jadi alias "latest" didahulukan.
MODEL_BAWAAN = "gemini-flash-latest"
TUNGGU_DETIK = 20
MODEL_CADANGAN = ["gemini-flash-latest", "gemini-3.8-flash", "gemini-3.6-flash", "gemini-3.5-flash-lite"]

ATURAN_PROMPT = """Kamu membantu analis kredit di lembaga pembiayaan UMKM memutuskan sikap penyaluran kredit
per sektor (lapangan usaha) untuk bulan depan. Pakai HANYA angka di DATA. Jangan menambah angka atau fakta dari luar.

Pilihan keputusan per sektor:
- prioritas : kredit sektor ini diprediksi tumbuh kuat; layak ditambah penyalurannya
- normal    : lanjutkan seperti biasa
- pantau    : pertumbuhan melemah atau negatif setahun; salurkan dengan seleksi lebih ketat
- tahan     : kredit diprediksi menyusut tajam; tunda penambahan

Acuan: prediksi pertumbuhan bulan depan >= {prioritas}% condong ke prioritas, <= {tahan}% condong ke tahan.
Pertimbangkan juga pertumbuhan setahun dan porsi kredit. Jika mutu model lebih buruk dari baseline,
sebutkan bahwa prediksi kurang bisa diandalkan.

Jawab JSON saja dengan bentuk:
{{"ringkasan": "<2-3 kalimat untuk analis, sebut angka>",
  "sektor": [{{"sektor": "<nama persis dari DATA>", "keputusan": "<salah satu pilihan>",
              "alasan": "<1-2 kalimat, sebut angka dari DATA>",
              "angka_dipakai": ["<angka yang dikutip, mis. prediksi tumbuh 0,8%>"]}}],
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
            "sektor": p["sektor"], "wilayah": p["wilayah"], "periode_data": p["periode"],
            "baki_debet_miliar": round(float(p["baki_debet_miliar"]), 1),
            "porsi_kredit_persen": _angka(d, "porsi_kredit_persen"),
            "tumbuh_bulan_ini_persen": _bulat(p["tumbuh_kredit"]),
            "tumbuh_setahun_persen": _bulat(p["tumbuh_setahun"]),
            "prediksi_tumbuh_bulan_depan_persen": _bulat(p["tumbuh_prediksi"]),
            "faktor_diagnostik_terkuat": terkuat,
        })
    mutu = None
    if not evaluasi.empty:
        e = evaluasi.iloc[-1]
        mutu = {"periode": e["periode_dievaluasi"], "mae_model": float(e["mae_model"]),
                "mae_baseline": float(e["mae_baseline"]), "satuan": "poin persen pertumbuhan"}
    return {"sektor": sektor, "mutu_model_terakhir": mutu}


def _bulat(v):
    return None if pd.isna(v) else round(float(v), 2)


def _angka(df: pd.DataFrame, kol: str):
    if df.empty or kol not in df or pd.isna(df.iloc[0][kol]):
        return None
    return round(float(df.iloc[0][kol]), 2)


class ModelTidakAda(RuntimeError):
    def __init__(self, model: str):
        super().__init__(f"model {model} tidak ditemukan (HTTP 404)")


class AISibuk(RuntimeError):
    """Gangguan sementara di server AI (HTTP 429/500/503): coba lagi atau pindah model."""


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
        if e.code == 404:
            raise ModelTidakAda(model) from e
        if e.code in (429, 500, 502, 503, 504):
            raise AISibuk(f"{model} sibuk (HTTP {e.code})") from e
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
        pred = s["prediksi_tumbuh_bulan_depan_persen"] or 0.0
        setahun = s["tumbuh_setahun_persen"]
        if pred <= param["tumbuh_tahan"]:
            kep = "tahan"
        elif pred >= param["tumbuh_prioritas"] and (setahun is None or setahun > 0):
            kep = "prioritas"
        elif pred < 0 or (setahun is not None and setahun < 0):
            kep = "pantau"
        else:
            kep = "normal"
        teks_setahun = "-" if setahun is None else f"{setahun:.2f}%"
        hasil.append({"sektor": s["sektor"], "keputusan": kep,
                      "alasan": f"Prediksi tumbuh {pred:.2f}% bulan depan; tumbuh setahun {teks_setahun}.",
                      "angka_dipakai": [f"prediksi {pred:.2f}%", f"setahun {teks_setahun}"]})
    return {"ringkasan": "Saran dibuat dengan aturan cadangan karena AI tidak tersedia.",
            "sektor": hasil, "tidak_didukung_data": []}


def buat_saran(data: dict, param: dict[str, float]) -> tuple[dict, str]:
    """Mengembalikan (saran, sumber). sumber = nama model AI atau 'aturan cadangan (...)'."""
    kunci = os.environ.get("KUNCI_AI", "").strip()
    pilihan = os.environ.get("AI_MODEL", "").strip()
    daftar = ([pilihan] if pilihan else []) + [m for m in MODEL_CADANGAN if m != pilihan]
    if not kunci:
        return aturan_cadangan(data, param), "aturan cadangan (KUNCI_AI belum diatur)"
    prompt = ATURAN_PROMPT.format(prioritas=param["tumbuh_prioritas"], tahan=param["tumbuh_tahan"],
                                  data=json.dumps(data, ensure_ascii=False, indent=1))
    jawab, model, gagal = None, None, []
    for m in daftar:
        for percobaan in range(3):  # server sibuk: tunggu 20 dtk, 40 dtk, lalu pindah model
            try:
                jawab = json.loads(panggil_gemini(prompt, kunci, m))
                model = m
                break
            except ModelTidakAda as e:
                gagal.append(str(e))
                break
            except AISibuk as e:
                if percobaan == 2:
                    gagal.append(str(e))
                else:
                    time.sleep(TUNGGU_DETIK * (percobaan + 1))
            except (RuntimeError, json.JSONDecodeError, KeyError, IndexError) as e:
                return aturan_cadangan(data, param), f"aturan cadangan (AI gagal: {e})"
        if jawab is not None:
            break
    if jawab is None:
        return aturan_cadangan(data, param), f"aturan cadangan (AI gagal: {'; '.join(gagal)})"
    masalah = periksa(jawab, data)
    if masalah:
        return aturan_cadangan(data, param), f"aturan cadangan (jawaban AI ditolak: {'; '.join(masalah)})"
    return jawab, model
