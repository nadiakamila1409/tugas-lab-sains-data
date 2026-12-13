"""Dasbor Tugas Besar: empat jenis analitik kredit UMKM per sektor (data Bank Indonesia SEKI).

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
import model_kredit  # noqa: E402
from model_kredit import LABEL  # noqa: E402
from umum import KONFIG, baca_param  # noqa: E402

HASIL = Path(os.environ.get("HASIL_DIR", ROOT / "hasil"))
MODEL = Path(os.environ.get("MODEL_DIR", ROOT / "model"))
LOG = Path(os.environ.get("LOG_DIR", ROOT / "log"))

# Palet kategorikal berurutan tetap (tidak diputar); sektor di luar 8 terbesar memakai abu-abu.
PALET = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"]
ABU = "#9c9c9c"
NAIK, TURUN = "#008a17", "#dc3c3d"
KEPUTUSAN_IKON = {"prioritas": "🟢 prioritas", "normal": "⚪ normal", "pantau": "🟠 pantau", "tahan": "🔴 tahan"}
LABEL_SKENARIO = {
    "ubah_bunga_modal_kerja": ("Bunga kredit modal kerja", -2.0, 2.0),
    "ubah_bunga_investasi": ("Bunga kredit investasi", -2.0, 2.0),
    "ubah_bi_rate": ("BI-Rate", -1.0, 1.0),
    "inflasi_yoy": ("Inflasi tahunan", -2.0, 2.0),
}

st.set_page_config(page_title="Kredit UMKM per Sektor", layout="wide")
PARAM = baca_param()


def baca(nama: str, folder: Path = HASIL) -> pd.DataFrame:
    p = folder / nama
    return pd.read_csv(p) if p.exists() and p.stat().st_size > 0 else pd.DataFrame()


def gaya(fig: go.Figure, judul_y: str, tinggi: int = 380) -> go.Figure:
    fig.update_layout(height=tinggi, margin=dict(l=10, r=10, t=30, b=10), hovermode="x unified",
                      legend=dict(orientation="h", y=-0.15), yaxis_title=judul_y,
                      plot_bgcolor="rgba(0,0,0,0)")
    fig.update_xaxes(showgrid=False)
    fig.update_yaxes(gridcolor="rgba(128,128,128,0.2)", zeroline=True, zerolinecolor="rgba(128,128,128,0.4)")
    return fig


def triliun(miliar: float) -> str:
    return "Rp" + f"{miliar / 1000:,.1f}".replace(",", "_").replace(".", ",").replace("_", ".") + " T"


def persen(v) -> str:
    return "-" if pd.isna(v) else f"{v:+.2f}%".replace(".", ",")


panel = baca("panel_bulanan.csv")
if panel.empty:
    st.title("Kredit UMKM per Sektor")
    st.warning("Belum ada hasil. Isi data/masuk/kredit_umkm.csv lalu jalankan `python etl/perbarui.py`.")
    st.stop()

ringkas = baca("deskriptif_ringkas.csv")
prediksi = baca("prediksi_bulan_depan.csv")
korelasi = baca("diagnostik_korelasi.csv")
terlemah = baca("diagnostik_bulan_terlemah.csv")
kontrib = baca("diagnostik_kontribusi.csv")
evaluasi = baca("evaluasi-ulang.csv", MODEL)
uji = baca("uji-mundur.csv", MODEL)
saran_path = HASIL / "saran_ai.json"
saran = json.loads(saran_path.read_text(encoding="utf-8")) if saran_path.exists() else None
status = json.loads((LOG / "status.json").read_text()) if (LOG / "status.json").exists() else {}
putus = model_kredit.baca_periode_putus(KONFIG / "periode_putus.csv")

# ---------------- Kepala ----------------
st.title("Kredit UMKM per Sektor: sistem pendukung keputusan penyaluran")
wilayah = st.selectbox("Wilayah", sorted(panel["wilayah"].unique()))
p = model_kredit.siapkan(panel[panel["wilayah"] == wilayah], putus)
p["tanggal"] = p["periode"].dt.to_timestamp()
akhir = p["periode"].max()
st.caption(f"Data terakhir: **{akhir}** · pembaruan: {status.get('terakhir', '-')} WIB · "
           f"sumber: {', '.join(sorted(panel['sumber'].astype(str).unique()))}")
if panel["sumber"].astype(str).str.contains("PALSU").any():
    st.error("Dasbor sedang memakai DATA UJI PALSU. Ganti dengan data asli sebelum dipakai.")

urut = p[p["periode"] == akhir].sort_values("baki_debet_miliar", ascending=False)["sektor"].tolist()
warna = {s: (PALET[i] if i < len(PALET) else ABU) for i, s in enumerate(urut)}
pilih = st.multiselect("Sektor yang ditampilkan (maks. 8)", urut, default=urut[:4], max_selections=8)
if not pilih:
    st.stop()

tab1, tab2, tab3, tab4, tab5 = st.tabs(
    ["1 · Apa yang terjadi", "2 · Mengapa", "3 · Bulan depan", "4 · Saran (AI)", "Mutu data & log"])

# ---------------- 1. Deskriptif ----------------
with tab1:
    st.subheader("Deskriptif: posisi dan pertumbuhan kredit UMKM per sektor")
    r = ringkas[(ringkas["wilayah"] == wilayah)]
    total = r["baki_debet_miliar"].sum()
    kol = st.columns(4)
    kol[0].metric(f"Total kredit UMKM {akhir}", triliun(total))
    for c, (_, b) in zip(kol[1:], r[r["sektor"].isin(pilih)].head(3).iterrows()):
        c.metric(f"{b['sektor'][:30]}", triliun(b["baki_debet_miliar"]),
                 f"{persen(b['tumbuh_setahun'])} setahun")
    kiri, kanan = st.columns(2)
    with kiri:
        st.markdown("**Baki debet kredit UMKM (Rp miliar)**")
        fig = go.Figure()
        for s in pilih:
            d = p[p["sektor"] == s]
            fig.add_scatter(x=d["tanggal"], y=d["baki_debet_miliar"], name=s, mode="lines",
                            line=dict(width=2, color=warna[s]))
        for b in putus:
            fig.add_vline(x=pd.Period(b, freq="M").to_timestamp(), line=dict(color=ABU, dash="dot", width=1))
        st.plotly_chart(gaya(fig, "Rp miliar"), use_container_width=True)
    with kanan:
        st.markdown("**Pertumbuhan setahun (%)**")
        fig = go.Figure()
        for s in pilih:
            d = p[p["sektor"] == s]
            fig.add_scatter(x=d["tanggal"], y=d["tumbuh_setahun"], name=s, mode="lines",
                            line=dict(width=2, color=warna[s]))
        st.plotly_chart(gaya(fig, "% dibanding 12 bulan lalu"), use_container_width=True)
    if putus:
        st.caption("Garis titik-titik = perubahan cakupan data BI (Jan 2025); lonjakan di bulan itu bukan pertumbuhan sungguhan.")
    st.markdown(f"**Semua sektor, bulan {akhir}**")
    st.dataframe(r.rename(columns={
        "baki_debet_miliar": "baki debet (Rp M)", "porsi_kredit_persen": "porsi (%)",
        "tumbuh_kredit": "tumbuh bulan ini (%)", "tumbuh_setahun": "tumbuh setahun (%)"}),
        hide_index=True, use_container_width=True)

# ---------------- 2. Diagnostik ----------------
with tab2:
    st.subheader("Diagnostik: kenapa kredit sektor ini melambat atau menyusut?")
    s = st.selectbox("Pilih sektor", pilih, key="diag")
    a, b = st.columns(2)
    with a:
        st.markdown("**Kaitan kondisi bulan ini dengan pertumbuhan kredit bulan depan**")
        k = korelasi[(korelasi["wilayah"] == wilayah) & (korelasi["sektor"] == s)].sort_values("korelasi")
        if k.empty:
            st.info("Belum cukup bulan atau sektor terlalu kecil untuk dihitung.")
        else:
            fig = go.Figure(go.Bar(x=k["korelasi"], y=k["label"], orientation="h",
                                   marker_color=[NAIK if v > 0 else TURUN for v in k["korelasi"]],
                                   hovertemplate="%{y}: r = %{x:.2f}<extra></extra>"))
            fig.update_xaxes(range=[-1, 1])
            st.plotly_chart(gaya(fig, "", 340), use_container_width=True)
            st.caption("Hijau = bila faktor ini tinggi, kredit bulan depan cenderung tumbuh lebih cepat; "
                       "merah = cenderung melambat. Korelasi bukan sebab-akibat.")
    with b:
        st.markdown("**Penyumbang prediksi pertumbuhan bulan depan (model)**")
        kk = kontrib[(kontrib["wilayah"] == wilayah) & (kontrib["sektor"] == s)]
        if kk.empty:
            st.info("Sektor ini tidak diprediksi (terlalu kecil) atau model belum dilatih.")
        else:
            v = kk.drop(columns=["wilayah", "sektor"]).iloc[0].sort_values().rename(index=LABEL)
            fig = go.Figure(go.Bar(x=v.values, y=v.index, orientation="h",
                                   marker_color=[NAIK if x > 0 else TURUN for x in v.values],
                                   hovertemplate="%{y}: %{x:+.3f} poin<extra></extra>"))
            st.plotly_chart(gaya(fig, "", 340), use_container_width=True)
            st.caption("Poin persen pertumbuhan yang disumbangkan tiap faktor dibanding kondisi rata-rata.")
    st.markdown("**Bulan dengan pertumbuhan terlemah dibanding rata-rata sektor**")
    t = terlemah[(terlemah["wilayah"] == wilayah) & (terlemah["sektor"] == s)].drop(columns=["wilayah", "sektor"])
    st.dataframe(t, hide_index=True, use_container_width=True)

# ---------------- 3. Prediktif ----------------
with tab3:
    st.subheader("Prediktif: kredit UMKM bulan depan dengan biaya kredit tertentu")
    m = model_kredit.muat(MODEL / "model_kredit.json")
    if m is None or prediksi.empty:
        st.info(f"Model belum dilatih (butuh minimal {int(PARAM['min_bulan_latih'])} bulan data).")
    else:
        dipakai = [f for f in model_kredit.FITUR_SKENARIO if f in m["fitur"]]
        st.markdown("Geser untuk mencoba skenario: **berapa poin persen lebih tinggi/rendah dari kenyataan** "
                    "suku bunga dan inflasi bulan ini.")
        ubah = {}
        if dipakai:
            kol = st.columns(len(dipakai))
            for c, f in zip(kol, dipakai):
                nama, lo, hi = LABEL_SKENARIO[f]
                ubah[f] = c.slider(nama, lo, hi, 0.0, 0.25)
        else:
            st.warning("Data suku bunga belum tersedia, jadi skenario biaya belum bisa dicoba.")
        sken = model_kredit.prediksi_bulan_depan(m, p, ubah)
        sken = sken[sken["sektor"].isin(pilih)]
        dasar = prediksi[prediksi["wilayah"] == wilayah][["sektor", "tumbuh_prediksi"]].rename(
            columns={"tumbuh_prediksi": "prediksi dasar (%)"})
        tabel = sken.merge(dasar, on="sektor")
        tabel = tabel[["sektor", "periode", "baki_debet_miliar", "tumbuh_kredit", "periode_prediksi",
                       "prediksi dasar (%)", "tumbuh_prediksi", "baki_prediksi_miliar"]].rename(columns={
            "baki_debet_miliar": "baki sekarang (Rp M)", "tumbuh_kredit": "tumbuh bulan ini (%)",
            "tumbuh_prediksi": "prediksi skenario (%)", "baki_prediksi_miliar": "baki skenario (Rp M)"})
        st.dataframe(tabel.round(2), hide_index=True, use_container_width=True)
        st.caption("Hubungan suku bunga dengan pertumbuhan kredit di model ini adalah pola historis, bukan sebab-akibat; "
                   "lihat juga uji di bawah: menambah variabel suku bunga hanya sedikit mengubah akurasi.")

        st.markdown("**Evaluasi ulang: galat model vs baseline (rata-rata pertumbuhan 3 bulan terakhir)**")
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
            st.plotly_chart(gaya(fig, "MAE (poin persen pertumbuhan)"), use_container_width=True)
            menang = int((ev["mae_model"] < ev["mae_baseline"]).sum())
            st.caption(f"Model lebih baik dari baseline di {menang} dari {len(ev)} bulan. "
                       f"Model dilatih dengan data s.d. {m['dilatih_sampai']}. Aturan: kalah dari baseline "
                       f"{int(PARAM['kalah_baseline_maks'])} kali berturut-turut → dilatih ulang otomatis.")
            st.dataframe(ev, hide_index=True, use_container_width=True)

# ---------------- 4. Preskriptif ----------------
with tab4:
    st.subheader("Preskriptif: sikap penyaluran kredit per sektor bulan depan")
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
