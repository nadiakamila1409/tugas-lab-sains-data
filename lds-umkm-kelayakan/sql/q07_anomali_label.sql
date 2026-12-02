-- Q07 (diagnostik): Seberapa konsisten label status dengan indikator keuangan?
-- Menghitung (a) UMKM berlabel sehat tetapi menunjukkan >= 2 tanda bahaya, dan
-- (b) UMKM berlabel berisiko tetapi tanpa satu pun tanda bahaya. Keduanya perlu ditinjau analis.
WITH hitung AS (
    SELECT *,
           (flag_dscr_rendah + flag_margin_tipis + flag_cicilan_berat + flag_kas_tipis) AS jumlah_tanda
    FROM v_umkm_diagnosis
)
SELECT
    status_kesehatan                                         AS status,
    jumlah_tanda                                             AS jumlah_tanda_bahaya,
    COUNT(*)                                                 AS jumlah_umkm,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (PARTITION BY status_kesehatan), 1) AS persen_dalam_status
FROM hitung
GROUP BY status_kesehatan, jumlah_tanda
ORDER BY status_kesehatan DESC, jumlah_tanda;
