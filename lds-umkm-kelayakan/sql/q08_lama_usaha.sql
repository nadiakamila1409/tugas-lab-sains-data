-- Q08 (diagnostik): Apakah usaha yang lebih lama berdiri lebih sehat, dan apakah polanya sama di tiap sektor?
SELECT
    kelompok_lama_usaha                                      AS lama_usaha,
    nama_sektor                                              AS sektor,
    COUNT(*)                                                 AS jumlah_umkm,
    ROUND(100.0 * SUM(status_kesehatan = 'Berisiko Likuiditas') / COUNT(*), 1) AS persen_berisiko,
    ROUND(AVG(margin) * 100, 1)                              AS rata_margin_persen
FROM v_umkm_fitur
GROUP BY kelompok_lama_usaha, nama_sektor
ORDER BY kelompok_lama_usaha, nama_sektor;
