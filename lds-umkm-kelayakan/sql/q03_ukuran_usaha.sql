-- Q03 (deskriptif): Apakah usaha yang lebih besar (pendapatan lebih tinggi) lebih sehat?
-- Kuartil 1 = 25% UMKM dengan pendapatan terendah, kuartil 4 = tertinggi.
WITH kuartil AS (
    SELECT *, NTILE(4) OVER (ORDER BY pendapatan_bulanan_juta) AS kuartil_pendapatan
    FROM v_umkm_fitur
)
SELECT
    kuartil_pendapatan                                       AS kuartil,
    ROUND(MIN(pendapatan_bulanan_juta), 1)                   AS pendapatan_min_juta,
    ROUND(MAX(pendapatan_bulanan_juta), 1)                   AS pendapatan_maks_juta,
    COUNT(*)                                                 AS jumlah_umkm,
    SUM(status_kesehatan = 'Berisiko Likuiditas')            AS jumlah_berisiko,
    ROUND(100.0 * SUM(status_kesehatan = 'Berisiko Likuiditas') / COUNT(*), 1) AS persen_berisiko,
    ROUND(AVG(margin) * 100, 1)                              AS rata_margin_persen
FROM kuartil
GROUP BY kuartil_pendapatan
ORDER BY kuartil_pendapatan;
