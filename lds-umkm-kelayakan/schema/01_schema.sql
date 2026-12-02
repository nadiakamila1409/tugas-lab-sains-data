-- Skema database SQLite: Sistem Penilaian Kelayakan dan Risiko Likuiditas UMKM
-- Dibuat ulang dari nol oleh etl/build_db.py (semua tabel di-DROP lalu dibuat lagi).
-- Satuan uang: juta rupiah per bulan, kecuali dinyatakan lain.

PRAGMA foreign_keys = ON;

DROP VIEW  IF EXISTS v_umkm_diagnosis;
DROP VIEW  IF EXISTS v_umkm_fitur;
DROP TABLE IF EXISTS ref_minat_publik;
DROP TABLE IF EXISTS ref_kalender;
DROP TABLE IF EXISTS ref_harga_pangan;
DROP TABLE IF EXISTS ref_makro;
DROP TABLE IF EXISTS log_mutu_data;
DROP TABLE IF EXISTS param_ambang;
DROP TABLE IF EXISTS umkm;
DROP TABLE IF EXISTS dim_sektor;

-- Kategori 1: profil keuangan UMKM (data inti)
CREATE TABLE dim_sektor (
    sektor_id   INTEGER PRIMARY KEY,
    nama_sektor TEXT NOT NULL UNIQUE
);

CREATE TABLE umkm (
    id_umkm                  TEXT PRIMARY KEY,
    sektor_id                INTEGER NOT NULL REFERENCES dim_sektor(sektor_id),
    pendapatan_bulanan_juta  REAL NOT NULL CHECK (pendapatan_bulanan_juta > 0),
    hpp_juta                 REAL NOT NULL CHECK (hpp_juta >= 0),
    biaya_operasional_juta   REAL NOT NULL CHECK (biaya_operasional_juta >= 0),
    cicilan_utang_juta       REAL NOT NULL CHECK (cicilan_utang_juta >= 0),
    saldo_kas_juta           REAL NOT NULL CHECK (saldo_kas_juta >= 0),
    lama_usaha_bulan         INTEGER NOT NULL CHECK (lama_usaha_bulan >= 0),
    status_kesehatan         TEXT NOT NULL
        CHECK (status_kesehatan IN ('Sehat / Layak Kredit', 'Berisiko Likuiditas'))
);

-- Ambang keputusan (dapat diubah analis; dipakai view diagnosis dan Tugas-3)
CREATE TABLE param_ambang (
    nama        TEXT PRIMARY KEY,
    nilai       REAL NOT NULL,
    keterangan  TEXT NOT NULL
);

-- Hasil pemeriksaan mutu data setiap kali database dibangun
CREATE TABLE log_mutu_data (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    dijalankan  TEXT NOT NULL,
    nama_cek    TEXT NOT NULL,
    lulus       INTEGER NOT NULL CHECK (lulus IN (0, 1)),
    nilai       TEXT,
    catatan     TEXT
);

-- Kategori 2: biaya modal dan makro (BI Rate, inflasi, bunga KUR)
CREATE TABLE ref_makro (
    periode     TEXT NOT NULL,          -- format YYYY-MM
    indikator   TEXT NOT NULL,          -- 'bi_rate', 'inflasi_yoy', 'bunga_kur'
    nilai       REAL NOT NULL,          -- persen
    sumber      TEXT NOT NULL,
    diambil_pada TEXT NOT NULL,
    PRIMARY KEY (periode, indikator)
);

-- Kategori 3: harga bahan baku (PIHPS Nasional)
CREATE TABLE ref_harga_pangan (
    tanggal     TEXT NOT NULL,          -- YYYY-MM-DD
    komoditas   TEXT NOT NULL,
    harga_rp_kg REAL NOT NULL,
    sumber      TEXT NOT NULL,
    diambil_pada TEXT NOT NULL,
    PRIMARY KEY (tanggal, komoditas)
);

-- Kategori 4: kalender dan minat publik
CREATE TABLE ref_kalender (
    tanggal     TEXT NOT NULL,
    nama_lokal  TEXT NOT NULL,
    nama_inggris TEXT,
    sumber      TEXT NOT NULL,
    diambil_pada TEXT NOT NULL,
    PRIMARY KEY (tanggal, nama_lokal)
);

CREATE TABLE ref_minat_publik (
    tanggal     TEXT NOT NULL,
    artikel     TEXT NOT NULL,
    tampilan    INTEGER NOT NULL,
    sumber      TEXT NOT NULL,
    diambil_pada TEXT NOT NULL,
    PRIMARY KEY (tanggal, artikel)
);

CREATE INDEX idx_umkm_sektor ON umkm(sektor_id);
CREATE INDEX idx_umkm_status ON umkm(status_kesehatan);
