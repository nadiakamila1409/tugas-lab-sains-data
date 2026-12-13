"""Pembaruan data terjadwal (Butir 1): satu perintah untuk seluruh siklus.

    ambil data otomatis -> cek mutu -> bangun database -> evaluasi ulang model
    -> analitik deskriptif/diagnostik/prediktif -> saran AI (preskriptif) -> tulis satu baris log

Dijalankan GitHub Actions tiap Senin 06.00 WIB (.github/workflows/perbarui.yml) atau manual:
    python etl/perbarui.py
    python etl/perbarui.py --tanpa-ambil        # hanya pakai berkas di data/masuk/ (tanpa internet)
    python etl/perbarui.py --latih-ulang        # paksa latih ulang model
    python etl/perbarui.py --data-uji           # coba dengan DATA UJI PALSU (keluaran ke tests/keluaran_uji/)

Kode keluar: 0 = OK, 3 = PERINGATAN mutu data (pemuatan dihentikan, database lama tidak diubah).
"""
from __future__ import annotations

import argparse
import json
import sqlite3
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ambil_otomatis  # noqa: E402
import analitik  # noqa: E402
import model_kredit  # noqa: E402
import mutu_bulanan  # noqa: E402
import saran_ai  # noqa: E402
from umum import (BERKAS, DATA_MASUK, DB_PATH, HASIL_DIR, KONFIG, LOG_DIR, MODEL_DIR, SCHEMA,  # noqa: E402
                  baca_param, baca_param_lengkap, sekarang_wib)

LOG_MD = LOG_DIR / "pembaruan.md"
STATUS = LOG_DIR / "status.json"
EVAL_CSV = MODEL_DIR / "evaluasi-ulang.csv"
MODEL_JSON = MODEL_DIR / "model_kredit.json"
KEPALA_LOG = ("# Log pembaruan data\n\n"
              "Satu baris per pembaruan (ditulis otomatis oleh `etl/perbarui.py`). "
              "Penanggung jawab data menambahkan tindakan pada baris PERINGATAN.\n\n"
              "| waktu (WIB) | baris baru | ganda | kosong | MAE model | MAE baseline | status |\n"
              "|---|---|---|---|---|---|---|\n")


def baca_berkas() -> dict[str, pd.DataFrame]:
    hasil = {}
    for nama, aturan in BERKAS.items():
        path = DATA_MASUK / nama
        if path.exists():
            df = pd.read_csv(path, dtype=str, keep_default_na=False)
        else:
            df = pd.DataFrame(columns=aturan["kolom"])
        hasil[nama] = df.apply(lambda s: s.str.strip()) if not df.empty else df
    return hasil


def tulis_log(waktu: str, baris_baru, ganda, kosong, mae_m, mae_b, status: str) -> None:
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    if not LOG_MD.exists():
        LOG_MD.write_text(KEPALA_LOG, encoding="utf-8")
    f = lambda v: "-" if v is None else (f"{v:.3f}".replace(".", ",") if isinstance(v, float) else str(v))  # noqa: E731
    status = status.replace("|", "/").replace("\n", " ")
    with LOG_MD.open("a", encoding="utf-8") as out:
        out.write(f"| {waktu} | {f(baris_baru)} | {f(ganda)} | {f(kosong)} | {f(mae_m)} | {f(mae_b)} | {status} |\n")


def bangun_db(berkas: dict[str, pd.DataFrame], cek: mutu_bulanan.HasilCek, waktu: str) -> None:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    tmp = DB_PATH.with_suffix(".tmp")
    tmp.unlink(missing_ok=True)
    conn = sqlite3.connect(tmp)
    try:
        conn.executescript(SCHEMA.read_text(encoding="utf-8"))
        tabel = {"kredit_umkm.csv": "kredit_umkm", "suku_bunga_kredit.csv": "suku_bunga_kredit",
                 "makro.csv": "ref_makro", "harga_pangan.csv": "ref_harga_pangan",
                 "kalender.csv": "ref_kalender"}
        for nama, t in tabel.items():
            df = berkas[nama]
            if df.empty:
                continue
            df = df.replace("", None)
            for k in BERKAS[nama]["angka"]:
                df[k] = pd.to_numeric(df[k])
            kol = BERKAS[nama]["kolom"]
            conn.executemany(f"INSERT INTO {t} ({','.join(kol)}) VALUES ({','.join('?' * len(kol))})",
                             df[kol].itertuples(index=False, name=None))
        conn.executemany("INSERT INTO param_ambang VALUES (?, ?, ?)", baca_param_lengkap())
        conn.executemany("INSERT INTO log_mutu_data (dijalankan, nama_cek, lulus, nilai, catatan) "
                         "VALUES (?, ?, ?, ?, ?)", [(waktu, *b) for b in cek.baris])
        conn.commit()
    finally:
        conn.close()
    tmp.replace(DB_PATH)  # database lama baru diganti setelah yang baru lengkap


def ringkas_cek(cek: mutu_bulanan.HasilCek) -> tuple[int | None, str | None]:
    nilai = {b[0]: b[2] for b in cek.baris}
    ganda = nilai.get("kredit_umkm:baris_ganda")
    kosong = nilai.get("kredit_umkm:nilai_kosong")
    return (int(ganda) if ganda is not None else None), (kosong.replace(".", ",") if kosong else None)


def baca_eval() -> pd.DataFrame:
    if EVAL_CSV.exists() and EVAL_CSV.stat().st_size > 0:
        return pd.read_csv(EVAL_CSV, dtype={"periode_dievaluasi": str})
    return pd.DataFrame()


def evaluasi_dan_latih(siap: pd.DataFrame, param: dict, paksa: bool) -> tuple[dict | None, list[str]]:
    catatan = []
    m = None if paksa else model_kredit.muat(MODEL_JSON)
    min_baki = param["min_baki_model"]
    n_bulan = siap["periode"].nunique()
    if m is None:
        if n_bulan < param["min_bulan_latih"]:
            return None, [f"model belum dilatih: baru {n_bulan} bulan data (minimal {int(param['min_bulan_latih'])})"]
        m = model_kredit.latih(siap, min_baki)
        if m is None:
            return None, ["model gagal dilatih: data terlalu sedikit"]
        model_kredit.simpan(m, MODEL_JSON)
        uji = model_kredit.uji_mundur(siap, min_baki)
        if not uji.empty:
            uji.to_csv(MODEL_DIR / "uji-mundur.csv", index=False)
        catatan.append(f"model dilatih (data s.d. {m['dilatih_sampai']})")
        return m, catatan

    # Evaluasi ulang pada bulan-bulan baru yang belum pernah dievaluasi
    ev = baca_eval()
    sudah = set(ev["periode_dievaluasi"]) if not ev.empty else set()
    batas = pd.Period(m["dilatih_sampai"], freq="M")
    ada_target = siap.loc[siap["tumbuh_bulan_depan"].notna(), "periode_depan"].dropna().unique()
    baru = [b for b in sorted(ada_target) if b > batas and str(b) not in sudah]
    for b in baru:
        e = model_kredit.evaluasi_bulan(m, siap, b)
        if e:
            e["model_dilatih_sampai"] = m["dilatih_sampai"]
            e["model_kalah"] = int(e["mae_model"] > e["mae_baseline"])
            ev = pd.concat([ev, pd.DataFrame([e])], ignore_index=True)
            catatan.append(f"evaluasi {e['periode_dievaluasi']}: MAE {e['mae_model']:.3f} vs baseline {e['mae_baseline']:.3f}")
    if baru and not ev.empty:
        MODEL_DIR.mkdir(parents=True, exist_ok=True)
        ev.to_csv(EVAL_CSV, index=False)

    # Aturan tindak lanjut: kalah dari baseline N kali berturut-turut -> latih ulang
    kalah_beruntun = 0
    if not ev.empty:
        for v in reversed(ev[ev["model_dilatih_sampai"] == m["dilatih_sampai"]]["model_kalah"].tolist()):
            if int(v) != 1:
                break
            kalah_beruntun += 1
    if kalah_beruntun >= param["kalah_baseline_maks"]:
        m = model_kredit.latih(siap, min_baki)
        model_kredit.simpan(m, MODEL_JSON)
        catatan.append(f"model kalah {kalah_beruntun}x berturut-turut, dilatih ulang (data s.d. {m['dilatih_sampai']})")
    return m, catatan


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--tanpa-ambil", action="store_true", help="jangan menarik data dari internet")
    p.add_argument("--latih-ulang", action="store_true", help="paksa latih ulang model")
    p.add_argument("--data-uji", action="store_true",
                   help="buat dan pakai DATA UJI PALSU; keluaran ke tests/keluaran_uji/ (tidak menyentuh data asli)")
    a = p.parse_args(argv)
    if a.data_uji:
        sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tests"))
        import buat_data_uji
        buat_data_uji.buat(DATA_MASUK)
        a.tanpa_ambil = True
        print(f"MODE UJI: data palsu di {DATA_MASUK}, keluaran di {LOG_DIR.parent}")

    waktu = sekarang_wib().strftime("%Y-%m-%d %H.%M")
    param = baca_param()
    catatan: list[str] = []

    if not a.tanpa_ambil:
        _, masalah = ambil_otomatis.jalankan()
        catatan += masalah

    berkas = baca_berkas()
    cek = mutu_bulanan.jalankan(berkas, param)
    ganda, kosong = ringkas_cek(cek)
    HASIL_DIR.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(cek.baris, columns=["nama_cek", "lulus", "nilai", "catatan"]).to_csv(
        HASIL_DIR / "mutu_terakhir.csv", index=False)

    status_lama = json.loads(STATUS.read_text()) if STATUS.exists() else {}
    jumlah = {n: len(df) for n, df in berkas.items()}
    baris_baru = sum(jumlah.values()) - sum(status_lama.get("jumlah_baris", {}).values())

    if berkas["kredit_umkm.csv"].empty:
        tulis_log(waktu, baris_baru, ganda, kosong, None, None,
                  "PERINGATAN: data/masuk/kredit_umkm.csv masih kosong, data tidak dimuat")
        print("PERINGATAN: data inti kosong. Isi data/masuk/kredit_umkm.csv (lihat data/masuk/README.md).")
        return 3
    if cek.gagal:
        daftar = ", ".join(f"{g[0]}={g[2]}" for g in cek.gagal)
        tulis_log(waktu, baris_baru, ganda, kosong, None, None,
                  f"PERINGATAN: {daftar}; data minggu ini tidak dimuat")
        print(f"PERINGATAN mutu data: {daftar}. Database lama tidak diubah.")
        return 3

    bangun_db(berkas, cek, waktu)
    with sqlite3.connect(DB_PATH) as conn:
        panel = pd.read_sql("SELECT * FROM v_panel_bulanan", conn)
    siap = model_kredit.siapkan(panel, model_kredit.baca_periode_putus(KONFIG / "periode_putus.csv"))

    m, cat_model = evaluasi_dan_latih(siap, param, a.latih_ulang)
    catatan += cat_model

    # Hasil analitik untuk dasbor dan memo
    panel.to_csv(HASIL_DIR / "panel_bulanan.csv", index=False)
    desk = analitik.deskriptif(siap)
    kor = analitik.korelasi(siap, param["min_baki_model"])
    desk.to_csv(HASIL_DIR / "deskriptif_ringkas.csv", index=False)
    kor.to_csv(HASIL_DIR / "diagnostik_korelasi.csv", index=False)
    analitik.bulan_ekstrem(siap).to_csv(HASIL_DIR / "diagnostik_bulan_terlemah.csv", index=False)

    mae_m = mae_b = None
    ev = baca_eval()
    if not ev.empty:
        mae_m, mae_b = float(ev.iloc[-1]["mae_model"]), float(ev.iloc[-1]["mae_baseline"])

    if m is not None:
        pred = model_kredit.prediksi_bulan_depan(m, siap)
        pred.round(3).to_csv(HASIL_DIR / "prediksi_bulan_depan.csv", index=False)
        akhir = siap.groupby(["wilayah", "sektor"]).tail(1)
        akhir = akhir[akhir["tumbuh_kredit"].notna() & (akhir["baki_debet_miliar"] >= m["min_baki"])]
        kon = model_kredit.kontribusi(m, akhir)
        kon.insert(0, "sektor", akhir["sektor"].values)
        kon.insert(0, "wilayah", akhir["wilayah"].values)
        kon.round(4).to_csv(HASIL_DIR / "diagnostik_kontribusi.csv", index=False)

        data_ai = saran_ai.ringkas(pred, desk, kor, ev)
        saran, sumber = saran_ai.buat_saran(data_ai, param)
        (HASIL_DIR / "saran_ai.json").write_text(json.dumps(
            {"dibuat": waktu, "sumber": sumber, "data_masukan": data_ai, "saran": saran},
            indent=2, ensure_ascii=False), encoding="utf-8")
        catatan.append(f"saran: {sumber}")

    LOG_DIR.mkdir(parents=True, exist_ok=True)
    STATUS.write_text(json.dumps({"terakhir": waktu, "jumlah_baris": jumlah,
                                  "periode_terakhir": str(siap["periode"].max())}, indent=2))
    status = "OK" + (f" ({'; '.join(catatan)})" if catatan else "")
    tulis_log(waktu, baris_baru, ganda, kosong, mae_m, mae_b, status)
    print(status)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
