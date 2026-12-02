-- Q06 (diagnostik): Pada UMKM berisiko, apa penyebab yang paling sering di tiap sektor?
-- Dasar keputusan "perlu pendampingan apa". Ambang ada di tabel param_ambang
-- (DSCR < 1,25; margin < 15%; cicilan > 25% pendapatan; kas < 1 bulan biaya; arus kas bersih < 0).
SELECT
    nama_sektor                                              AS sektor,
    COUNT(*)                                                 AS jumlah_berisiko,
    ROUND(100.0 * SUM(flag_dscr_rendah)        / COUNT(*), 1) AS persen_dscr_rendah,
    ROUND(100.0 * SUM(flag_margin_tipis)       / COUNT(*), 1) AS persen_margin_tipis,
    ROUND(100.0 * SUM(flag_cicilan_berat)      / COUNT(*), 1) AS persen_cicilan_berat,
    ROUND(100.0 * SUM(flag_arus_kas_negatif)   / COUNT(*), 1) AS persen_arus_kas_negatif,
    ROUND(100.0 * SUM(flag_kas_tipis)          / COUNT(*), 1) AS persen_kas_tipis,
    SUM(flag_dscr_rendah + flag_margin_tipis + flag_cicilan_berat + flag_kas_tipis = 0)
                                                             AS tanpa_satu_pun_penyebab
FROM v_umkm_diagnosis
WHERE status_kesehatan = 'Berisiko Likuiditas'
GROUP BY nama_sektor
ORDER BY jumlah_berisiko DESC;
