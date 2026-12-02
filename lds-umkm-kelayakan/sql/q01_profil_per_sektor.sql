-- Q01 (deskriptif): Seperti apa profil keuangan UMKM di tiap sektor?
-- Keputusan terkait: gambaran portofolio sebelum menilai kelayakan.
SELECT
    nama_sektor                                              AS sektor,
    COUNT(*)                                                 AS jumlah_umkm,
    ROUND(AVG(pendapatan_bulanan_juta), 1)                   AS rata_pendapatan_juta,
    ROUND(AVG(margin) * 100, 1)                              AS rata_margin_persen,
    ROUND(AVG(rasio_cicilan) * 100, 1)                       AS rata_cicilan_persen_pendapatan,
    ROUND(AVG(saldo_kas_juta), 1)                            AS rata_saldo_kas_juta,
    SUM(status_kesehatan = 'Berisiko Likuiditas')            AS jumlah_berisiko,
    ROUND(100.0 * SUM(status_kesehatan = 'Berisiko Likuiditas') / COUNT(*), 1) AS persen_berisiko
FROM v_umkm_fitur
GROUP BY nama_sektor
ORDER BY persen_berisiko DESC;
