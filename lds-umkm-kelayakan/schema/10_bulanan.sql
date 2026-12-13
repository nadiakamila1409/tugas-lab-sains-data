-- Skema database Tugas Besar: data kredit UMKM BULANAN per sektor (data asli Bank Indonesia SEKI I.16).
-- Dibuat ulang dari nol oleh etl/perbarui.py setiap kali pembaruan berjalan.
-- Database lama Tugas-2 (db/umkm.db, data 1.200 UMKM tanpa tanggal) tidak dipakai lagi di sini.

DROP VIEW  IF EXISTS v_panel_bulanan;
DROP TABLE IF EXISTS kredit_umkm;
DROP TABLE IF EXISTS suku_bunga_kredit;
DROP TABLE IF EXISTS ref_makro;
DROP TABLE IF EXISTS ref_harga_pangan;
DROP TABLE IF EXISTS ref_kalender;
DROP TABLE IF EXISTS param_ambang;
DROP TABLE IF EXISTS log_mutu_data;

-- Data inti: posisi kredit UMKM dan NPL per sektor per bulan
CREATE TABLE kredit_umkm (
    periode           TEXT NOT NULL,      -- YYYY-MM
    wilayah           TEXT NOT NULL,      -- 'Indonesia' atau nama provinsi
    sektor            TEXT NOT NULL,      -- lapangan usaha seperti di tabel sumber
    baki_debet_miliar REAL NOT NULL CHECK (baki_debet_miliar > 0),
    npl_persen        REAL CHECK (npl_persen IS NULL OR (npl_persen >= 0 AND npl_persen <= 100)),  -- opsional; SEKI I.16 tidak memuat NPL
    sumber            TEXT NOT NULL,
    PRIMARY KEY (periode, wilayah, sektor)
);

-- Biaya kredit: suku bunga rata-rata kredit per sektor (boleh kosong bila tidak tersedia)
CREATE TABLE suku_bunga_kredit (
    periode      TEXT NOT NULL,
    sektor       TEXT NOT NULL,
    bunga_persen REAL NOT NULL CHECK (bunga_persen >= 0 AND bunga_persen <= 100),
    sumber       TEXT NOT NULL,
    PRIMARY KEY (periode, sektor)
);

-- Makro: BI-Rate, inflasi, bunga KUR, suku bunga kredit modal kerja/investasi bank umum
CREATE TABLE ref_makro (
    periode   TEXT NOT NULL,
    indikator TEXT NOT NULL,
    nilai     REAL NOT NULL,
    sumber    TEXT NOT NULL,
    PRIMARY KEY (periode, indikator)
);

-- Harga bahan baku harian (PIHPS), dirata-rata per bulan di view
CREATE TABLE ref_harga_pangan (
    tanggal     TEXT NOT NULL,
    komoditas   TEXT NOT NULL,
    harga_rp_kg REAL NOT NULL CHECK (harga_rp_kg > 0),
    sumber      TEXT NOT NULL,
    PRIMARY KEY (tanggal, komoditas)
);

-- Hari libur nasional (Nager.Date)
CREATE TABLE ref_kalender (
    tanggal    TEXT NOT NULL,
    nama_lokal TEXT NOT NULL,
    sumber     TEXT NOT NULL,
    PRIMARY KEY (tanggal, nama_lokal)
);

CREATE TABLE param_ambang (
    nama       TEXT PRIMARY KEY,
    nilai      REAL NOT NULL,
    keterangan TEXT NOT NULL
);

CREATE TABLE log_mutu_data (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    dijalankan TEXT NOT NULL,
    nama_cek   TEXT NOT NULL,
    lulus      INTEGER NOT NULL CHECK (lulus IN (0, 1)),
    nilai      TEXT,
    catatan    TEXT
);

-- Satu baris = satu sektor di satu wilayah di satu bulan, lengkap dengan variabel penjelas.
CREATE VIEW v_panel_bulanan AS
WITH makro AS (
    SELECT periode,
           MAX(CASE WHEN indikator = 'bi_rate'     THEN nilai END) AS bi_rate,
           MAX(CASE WHEN indikator = 'inflasi_yoy' THEN nilai END) AS inflasi_yoy,
           MAX(CASE WHEN indikator = 'bunga_kur'   THEN nilai END) AS bunga_kur,
           MAX(CASE WHEN indikator = 'bunga_modal_kerja' THEN nilai END) AS bunga_modal_kerja,
           MAX(CASE WHEN indikator = 'bunga_investasi'   THEN nilai END) AS bunga_investasi
    FROM ref_makro GROUP BY periode
),
pangan AS (
    SELECT substr(tanggal, 1, 7) AS periode, AVG(harga_rp_kg) AS harga_pangan_rata
    FROM ref_harga_pangan GROUP BY substr(tanggal, 1, 7)
),
libur AS (
    SELECT substr(tanggal, 1, 7) AS periode, COUNT(*) AS jumlah_libur
    FROM ref_kalender GROUP BY substr(tanggal, 1, 7)
)
SELECT k.periode, k.wilayah, k.sektor, k.baki_debet_miliar, k.npl_persen,
       b.bunga_persen AS bunga_kredit,
       m.bi_rate, m.inflasi_yoy, m.bunga_kur, m.bunga_modal_kerja, m.bunga_investasi,
       p.harga_pangan_rata,
       COALESCE(l.jumlah_libur, 0) AS jumlah_libur,
       k.sumber
FROM kredit_umkm k
LEFT JOIN suku_bunga_kredit b ON b.periode = k.periode AND b.sektor = k.sektor
LEFT JOIN makro m  ON m.periode = k.periode
LEFT JOIN pangan p ON p.periode = k.periode
LEFT JOIN libur l  ON l.periode = k.periode;
