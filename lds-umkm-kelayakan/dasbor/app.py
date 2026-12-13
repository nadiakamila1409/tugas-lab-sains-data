"""Dasbor Tugas Besar: empat jenis analitik kredit UMKM per sektor.

Jalankan dari folder lds-umkm-kelayakan:
    streamlit run dasbor/app.py
    streamlit run dasbor/app.py -- --uji      # melihat hasil DATA UJI PALSU

Semua angka dibaca dari hasil/ dan model/, yang ditulis oleh python etl/perbarui.py.
Jadi setelah pembaruan berjalan, keempat bagian ikut berubah.
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "etl"))
import umum  # noqa: E402,F401  (membaca --uji dari sys.argv dan mengatur folder)
import model_npl  # noqa: E402
from analitik import PENJELAS  # noqa: E402
from umum import baca_param  # noqa: E402

HASIL = Path(os.environ.get("HASIL_DIR", ROOT / "hasil"))
MODEL = Path(os.environ.get("MODEL_DIR", ROOT / "model"))
LOG = Path(os.environ.get("LOG_DIR", ROOT / "log"))

# Palet kategorikal berurutan tetap (tidak diputar); sektor di luar 8 teratas memakai abu-abu.
PALET = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"]
ABU = "#9c9c9c"
KRITIS = "#dc3c3d"
KEPUTUSAN_IKON = {"prioritas": "🟢 prioritas", "normal": "⚪ normal", "pantau": "🟠 pantau", "tahan": "🔴 tahan"}

st.set_page_config(page_title="Risiko Kredit UMKM per Sektor", layout="wide")


def baca(nama: str, folder: Path = HASIL) -> pd.DataFrame:
    p = folder / nama
    return pd.read_csv(p) if p.exists() else pd.DataFrame()


def gaya(fig: go.Figure, judul_y: str) -> go.Figure:
    fig.update_layout(height=380, margin=dict(l=10, r=10, t=30, b=10), hovermode="x unified",
                      legend=dict(orientation="h", y=-0.15), yaxis_title=judul_y,
                      plot_bgcolor="rgba(0,0,0,0)")
    fig.update_xaxes(showgrid=False)
    fig.update_yaxes(gridcolor="rgba(128,128,128,0.2)", zeroline=False)
    return fig


panel = baca("panel_bulanan.csv")
if panel.empty:
    st.title("Risiko Kredit UMKM per Sektor")
    st.warning("Belum ada hasil. Isi data/masuk/kredit_umkm.csv lalu jalankan `python etl/perbarui.py`.")
    st.stop()

ringkas = baca("deskriptif_ringkas.csv")
prediksi = baca("prediksi_bulan_depan.csv")
korelasi = baca("diagnostik_korelasi.csv")
tinggi = baca("diagnostik_bulan_tertinggi.csv")
kontrib = baca("diagnostik_kontribusi.csv")
evaluasi = baca("evaluasi-ulang.csv", MODEL)
uji = baca("uji-mundur.csv", MODEL)
saran_path = HASIL / "saran_ai.json"
saran = json.loads(saran_path.read_text(encoding="utf-8")) if saran_path.exists() else None
LABEL = {**PENJELAS, "npl_persen": "tingkat NPL bulan ini", "d_npl": "perubahan NPL bulan ini"}
BATAS = baca_param()["npl_waspada"]
status = json.loads((LOG / "status.json").read_text()) if (LOG / "status.json").exists() else {}

# ---------------- Kepala ----------------
st.title("Risiko Kredit UMKM per Sektor")
wilayah = st.selectbox("Wilayah", sorted(panel["wilayah"].unique()))
p = panel[panel["wilayah"] == wilayah].copy()
p["tanggal"] = pd.PeriodIndex(p["periode"], freq="M").to_timestamp()
akhir = p["periode"].max()
st.caption(f"Data terakhir: **{akhir}** · pembaruan: {status.get('terakhir', '-')} WIB · "
           f"sumber: {', '.join(sorted(p['sumber'].unique())) if 'sumber' in p else 'lihat data/masuk'}")
if p.get("sumber", pd.Series(dtype=str)).astype(str).str.contains("PALSU").any():
    st.error("Dasbor sedang memakai DATA UJI PALSU. Ganti dengan data asli sebelum dipakai.")

urut = (p[p["periode"] == akhir].sort_values("baki_debet_miliar", ascending=False)["sektor"].tolist())
warna = {s: (PALET[i] if i < len(PALET) else ABU) for i, s in enumerate(urut)}
pilih = st.multiselect("Sektor yang ditampilkan (maks. 8)", urut, default=urut[:4], max_selections=8)
if not pilih:
    st.stop()

tab1, tab2, tab3, tab4, tab5 = st.tabs(
    ["1 · Apa yang terjadi", "2 · Mengapa", "3 · Bulan depan", "4 · Saran (AI)", "Mutu data & log"])

# ---------------- 1. Deskriptif ----------------
with tab1:
    st.subheader("Deskriptif: posisi kredit dan NPL UMKM per sektor")
    r = ringkas[(ringkas["wilayah"] == wilayah) & ringkas["sektor"].isin(pilih)]
    kol = st.columns(min(4, len(r)) or 1)
    for c, (_, b) in zip(kol, r.head(4).iterrows()):
        delta = None if pd.isna(b["npl_persen_setahun_lalu"]) else f"{b['npl_persen'] - b['npl_persen_setahun_lalu']:+.2f} poin vs setahun lalu"
        c.metric(f"NPL {b['sektor'][:28]}", f"{b['npl_persen']:.2f}%", delta, delta_color="inverse")
    kiri, kanan = st.columns(2)
    with kiri:
        st.markdown("**Baki debet kredit UMKM (Rp miliar)**")
        fig = go.Figure()
        for s in pilih:
            d = p[p["sektor"] == s]
            fig.add_scatter(x=d["tanggal"], y=d["baki_debet_miliar"], name=s, mode="lines",
                            line=dict(width=2, color=warna[s]))
        st.plotly_chart(gaya(fig, "Rp miliar"), use_container_width=True)
    with kanan:
        st.markdown("**NPL kredit UMKM (%)**")
        fig = go.Figure()
        for s in pilih:
            d = p[p["sektor"] == s]
            fig.add_scatter(x=d["tanggal"], y=d["npl_persen"], name=s, mode="lines",
                            line=dict(width=2, color=warna[s]))
        fig.add_hline(y=BATAS, line=dict(color=KRITIS, dash="dot", width=1),
                      annotation_text=f"batas waspada {BATAS:g}%", annotation_position="top left")
        st.plotly_chart(gaya(fig, "NPL (%)"), use_container_width=True)
    st.markdown(f"**Ringkasan bulan {akhir}**")
    st.dataframe(r.rename(columns={
        "baki_debet_miliar": "baki debet (Rp M)", "porsi_kredit_persen": "porsi (%)",
        "tumbuh_setahun_persen": "tumbuh setahun (%)", "npl_persen": "NPL (%)",
        "npl_persen_setahun_lalu": "NPL setahun lalu (%)"}), hide_index=True, use_container_width=True)

# ---------------- 2. Diagnostik ----------------
with tab2:
    st.subheader("Diagnostik: kenapa NPL sektor ini tinggi atau naik?")
    s = st.selectbox("Pilih sektor", pilih, key="diag")
    a, b = st.columns(2)
    with a:
        st.markdown("**Kaitan kondisi bulan ini dengan kenaikan NPL bulan depan**")
        k = korelasi[(korelasi["wilayah"] == wilayah) & (korelasi["sektor"] == s)].sort_values("korelasi")
        if k.empty:
            st.info("Belum cukup bulan untuk menghitung korelasi (minimal 8).")
        else:
            fig = go.Figure(go.Bar(x=k["korelasi"], y=k["label"], orientation="h",
                                   marker_color=[KRITIS if v > 0 else PALET[0] for v in k["korelasi"]],
                                   hovertemplate="%{y}: r = %{x:.2f}<extra></extra>"))
            fig.update_xaxes(range=[-1, 1])
            st.plotly_chart(gaya(fig, ""), use_container_width=True)
            st.caption("Positif (merah) = bila faktor ini tinggi, NPL bulan depan cenderung naik. "
                       "Korelasi bukan sebab-akibat.")
    with b:
        st.markdown("**Penyumbang prediksi perubahan NPL bulan depan (model)**")
        kk = kontrib[(kontrib["wilayah"] == wilayah) & (kontrib["sektor"] == s)]
        if kk.empty:
            st.info("Model belum dilatih.")
        else:
            v = kk.drop(columns=["wilayah", "sektor"]).iloc[0].sort_values().rename(index=LABEL)
            fig = go.Figure(go.Bar(x=v.values, y=v.index, orientation="h",
                                   marker_color=[KRITIS if x > 0 else PALET[0] for x in v.values],
                                   hovertemplate="%{y}: %{x:+.3f} poin<extra></extra>"))
            st.plotly_chart(gaya(fig, ""), use_container_width=True)
            st.caption("Poin persen NPL yang disumbangkan tiap faktor dibanding kondisi rata-rata.")
    st.markdown("**Bulan dengan NPL tertinggi dibanding rata-rata sektor**")
    t = tinggi[(tinggi["wilayah"] == wilayah) & (tinggi["sektor"] == s)].drop(columns=["wilayah", "sektor"])
    st.dataframe(t, hide_index=True, use_container_width=True)

# ---------------- 3. Prediktif ----------------
with tab3:
    st.subheader("Prediktif: NPL bulan depan dengan biaya kredit tertentu")
    m = model_npl.muat(MODEL / "model_npl.json")
    if m is None or prediksi.empty:
        st.info("Model belum dilatih (butuh minimal 12 bulan data).")
    else:
        st.markdown("Geser untuk mencoba skenario biaya. Angka = perubahan dari kondisi bulan terakhir (poin persen).")
        c1, c2, c3 = st.columns(3)
        ubah = {}
        if "bunga_kredit" in m["fitur"]:
            ubah["bunga_kredit"] = c1.slider("Suku bunga kredit", -3.0, 3.0, 0.0, 0.25)
        if "bi_rate" in m["fitur"]:
            ubah["bi_rate"] = c2.slider("BI-Rate", -2.0, 2.0, 0.0, 0.25)
        if "inflasi_yoy" in m["fitur"]:
            ubah["inflasi_yoy"] = c3.slider("Inflasi tahunan", -3.0, 3.0, 0.0, 0.25)
        siap = model_npl.siapkan(panel[panel["wilayah"] == wilayah])
        sken = model_npl.prediksi_bulan_depan(m, siap, ubah)
        sken = sken[sken["sektor"].isin(pilih)].rename(columns={"npl_prediksi": "NPL skenario (%)"})
        dasar = prediksi[(prediksi["wilayah"] == wilayah)][["sektor", "npl_prediksi"]].rename(
            columns={"npl_prediksi": "NPL prediksi dasar (%)"})
        tabel = sken.merge(dasar, on="sektor")[["sektor", "periode", "npl_persen", "periode_prediksi",
                                                 "NPL prediksi dasar (%)", "NPL skenario (%)"]]
        st.dataframe(tabel.rename(columns={"npl_persen": "NPL sekarang (%)"}).round(2),
                     hide_index=True, use_container_width=True)

        st.markdown("**Evaluasi ulang: galat model vs baseline (NPL bulan depan = bulan ini)**")
        ev = pd.concat([uji.assign(jenis="uji awal"), evaluasi.assign(jenis="evaluasi ulang")], ignore_index=True)
        if ev.empty:
            st.info("Evaluasi ulang muncul setelah ada bulan baru sejak model dilatih.")
        else:
            fig = go.Figure()
            fig.add_scatter(x=ev["periode_dievaluasi"], y=ev["mae_model"], name="MAE model",
                            mode="lines+markers", line=dict(width=2, color=PALET[0]), marker=dict(size=8))
            fig.add_scatter(x=ev["periode_dievaluasi"], y=ev["mae_baseline"], name="MAE baseline",
                            mode="lines+markers", line=dict(width=2, color=PALET[1], dash="dash"), marker=dict(size=8))
            fig.update_xaxes(type="category")
            st.plotly_chart(gaya(fig, "MAE (poin persen NPL)"), use_container_width=True)
            st.caption(f"Model dilatih dengan data s.d. {m['dilatih_sampai']}. "
                       "Aturan: kalah dari baseline 2 kali berturut-turut → model dilatih ulang otomatis.")
            st.dataframe(ev, hide_index=True, use_container_width=True)

# ---------------- 4. Preskriptif ----------------
with tab4:
    st.subheader("Preskriptif: sikap pembiayaan per sektor bulan depan")
    if not saran:
        st.info("Saran belum dibuat (model belum dilatih).")
    else:
        sumber = saran["sumber"]
        (st.warning if sumber.startswith("aturan") else st.success)(f"Dibuat {saran['dibuat']} WIB oleh: **{sumber}**")
        st.markdown(saran["saran"].get("ringkasan", ""))
        rows = [{"sektor": x["sektor"], "keputusan": KEPUTUSAN_IKON.get(x["keputusan"], x["keputusan"]),
                 "alasan": x.get("alasan", ""), "angka dipakai": "; ".join(x.get("angka_dipakai", []))}
                for x in saran["saran"]["sektor"]]
        st.dataframe(pd.DataFrame(rows), hide_index=True, use_container_width=True)
        tidak = saran["saran"].get("tidak_didukung_data") or []
        if tidak:
            st.markdown("**Ditandai AI sebagai tidak didukung data:** " + "; ".join(tidak))
        with st.expander("Angka yang dikirim ke AI (AI hanya boleh memakai ini)"):
            st.json(saran["data_masukan"])

# ---------------- Mutu & log ----------------
with tab5:
    st.subheader("Cek mutu data terakhir")
    mutu = baca("mutu_terakhir.csv")
    if not mutu.empty:
        mutu["hasil"] = mutu["lulus"].map({1: "✅ lulus", 0: "❌ gagal"})
        st.dataframe(mutu[["nama_cek", "hasil", "nilai", "catatan"]], hide_index=True, use_container_width=True)
    if (LOG / "pembaruan.md").exists():
        st.subheader("Log pembaruan")
        st.markdown((LOG / "pembaruan.md").read_text(encoding="utf-8"))
