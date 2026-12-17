import pandas as pd
import streamlit as st

# --- TAMBAHAN BARU: Filter Rentang Waktu & Preset Periode (di atas tab) ---
# Menggunakan variabel `panel_df` (atau sesuaikan nama DataFrame panel Anda) tanpa mengubah data aslinya.
_kol_periode_tambahan = next(
    (c for c in panel_df.columns if any(k in c.lower() for k in ["periode", "tanggal", "bulan", "date"])),
    None,
)

if _kol_periode_tambahan:
    _seri_tgl_tambahan = pd.to_datetime(panel_df[_kol_periode_tambahan], errors="coerce")
    _tgl_min_tambahan = _seri_tgl_tambahan.dropna().min()
    _tgl_max_tambahan = _seri_tgl_tambahan.dropna().max()

    if pd.notna(_tgl_min_tambahan) and pd.notna(_tgl_max_tambahan):
        _col_preset_t, _col_kustom_t = st.columns([2, 3])

        with _col_preset_t:
            preset_rentang_waktu = st.radio(
                "Preset rentang waktu",
                options=["Sejak Juni 2016", "3 Tahun Terakhir", "1 Tahun Terakhir", "Kustom"],
                index=0,
                horizontal=True,
                key="preset_rentang_waktu_bi",
            )

        _tgl_akhir_t = _tgl_max_tambahan
        if preset_rentang_waktu == "1 Tahun Terakhir":
            _tgl_awal_t = _tgl_max_tambahan - pd.DateOffset(years=1)
        elif preset_rentang_waktu == "3 Tahun Terakhir":
            _tgl_awal_t = _tgl_max_tambahan - pd.DateOffset(years=3)
        elif preset_rentang_waktu == "Kustom":
            with _col_kustom_t:
                _daftar_bln_t = sorted(
                    _seri_tgl_tambahan.dropna().dt.strftime("%Y-%m").unique().tolist()
                )
                if len(_daftar_bln_t) >= 2:
                    _bln_awal_t, _bln_akhir_t = st.select_slider(
                        "Rentang bulan kustom",
                        options=_daftar_bln_t,
                        value=(_daftar_bln_t[0], _daftar_bln_t[-1]),
                        key="slider_rentang_bulan_bi",
                    )
                    _tgl_awal_t = pd.to_datetime(_bln_awal_t)
                    _tgl_akhir_t = pd.to_datetime(_bln_akhir_t) + pd.offsets.MonthEnd(0)
                else:
                    _tgl_awal_t = _tgl_min_tambahan
        else:
            _tgl_awal_t = _tgl_min_tambahan

        _tgl_awal_t = max(_tgl_awal_t, _tgl_min_tambahan)
        _tgl_akhir_t = min(_tgl_akhir_t, _tgl_max_tambahan)

        # Variabel baru `panel_rentang_terpilih` (tidak menimpa `panel_df` yang sudah dipakai kode lama)
        panel_rentang_terpilih = panel_df[
            (_seri_tgl_tambahan >= _tgl_awal_t) & (_seri_tgl_tambahan <= _tgl_akhir_t)
        ].copy()

        st.caption(
            f"Rentang aktif: **{_tgl_awal_t.strftime('%Y-%m')}** s.d. **{_tgl_akhir_t.strftime('%Y-%m')}** "
            f"({len(panel_rentang_terpilih):,} baris)."
        )
