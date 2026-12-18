-- ============================================================================
-- 20_diagnostik_sektor.sql
-- Tujuan : Diagnostik kredit UMKM per sektor (YoY, MoM, kontribusi, share, korelasi)
-- Catatan: Sesuaikan nama tabel/kolom (`panel_umkm_bulanan`, `periode`, `sektor`,
--          `baki_debet`) agar cocok dengan schema/01_schema.sql & 10_bulanan.sql
-- ============================================================================

-- 1. Metrik bulanan per sektor: MoM, YoY, dan pangsa (share) terhadap total UMKM
WITH base_sektor AS (
    SELECT
        periode,
        sektor,
        CAST(baki_debet AS REAL) AS baki_debet
    FROM panel_umkm_bulanan
    WHERE periode >= '2016-06'
      AND baki_debet IS NOT NULL
),
metrik_sektor AS (
    SELECT
        periode,
        sektor,
        baki_debet,
        LAG(baki_debet, 1) OVER (PARTITION BY sektor ORDER BY periode)  AS baki_prev_1m,
        LAG(baki_debet, 12) OVER (PARTITION BY sektor ORDER BY periode) AS baki_prev_12m,
        SUM(baki_debet) OVER (PARTITION BY periode)                    AS total_umkm_periode
    FROM base_sektor
)
SELECT
    periode,
    sektor,
    baki_debet,
    ROUND(100.0 * baki_debet / NULLIF(total_umkm_periode, 0), 2) AS share_persen,
    baki_debet - baki_prev_1m                                      AS delta_mom,
    ROUND(
        100.0 * (baki_debet - baki_prev_1m) / NULLIF(baki_prev_1m, 0),
        2
    )                                                              AS pertumbuhan_mom_persen,
    baki_debet - baki_prev_12m                                     AS delta_yoy,
    ROUND(
        100.0 * (baki_debet - baki_prev_12m) / NULLIF(baki_prev_12m, 0),
        2
    )                                                              AS pertumbuhan_yoy_persen
FROM metrik_sektor
ORDER BY periode DESC, baki_debet DESC;


-- 2. Kontribusi pertumbuhan YoY per sektor terhadap total perubahan kredit UMKM
WITH base_sektor AS (
    SELECT
        periode,
        sektor,
        CAST(baki_debet AS REAL) AS baki_debet
    FROM panel_umkm_bulanan
    WHERE periode >= '2016-06'
      AND baki_debet IS NOT NULL
),
delta_sektor AS (
    SELECT
        periode,
        sektor,
        baki_debet - LAG(baki_debet, 12) OVER (PARTITION BY sektor ORDER BY periode) AS delta_yoy
    FROM base_sektor
),
total_delta AS (
    SELECT
        periode,
        SUM(delta_yoy) AS total_delta_yoy
    FROM delta_sektor
    WHERE delta_yoy IS NOT NULL
    GROUP BY periode
)
SELECT
    d.periode,
    d.sektor,
    d.delta_yoy,
    t.total_delta_yoy,
    ROUND(100.0 * d.delta_yoy / NULLIF(t.total_delta_yoy, 0), 2) AS kontribusi_yoy_persen
FROM delta_sektor d
JOIN total_delta t
  ON d.periode = t.periode
WHERE d.delta_yoy IS NOT NULL
ORDER BY d.periode DESC, ABS(d.delta_yoy) DESC;


-- 3. Korelasi Pearson pertumbuhan YoY antarsektor (cocok untuk DuckDB / PostgreSQL)
-- Catatan: SQLite standar tidak punya fungsi CORR(); jika pakai SQLite, hitung
--          korelasi di Python/pandas (etl/analitik.py) dari hasil kueri #1.
WITH yoy_sektor AS (
    SELECT
        periode,
        sektor,
        (CAST(baki_debet AS REAL) - LAG(CAST(baki_debet AS REAL), 12) OVER (
            PARTITION BY sektor ORDER BY periode
        )) / NULLIF(LAG(CAST(baki_debet AS REAL), 12) OVER (
            PARTITION BY sektor ORDER BY periode
        ), 0) AS yoy_rate
    FROM panel_umkm_bulanan
    WHERE periode >= '2016-06'
)
SELECT
    a.sektor AS sektor_a,
    b.sektor AS sektor_b,
    ROUND(CORR(a.yoy_rate, b.yoy_rate), 4) AS korelasi_yoy
FROM yoy_sektor a
JOIN yoy_sektor b
  ON a.periode = b.periode
 AND a.sektor < b.sektor
WHERE a.yoy_rate IS NOT NULL
  AND b.yoy_rate IS NOT NULL
GROUP BY a.sektor, b.sektor
ORDER BY ABS(korelasi_yoy) DESC;
