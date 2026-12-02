-- Q02 (deskriptif): Berapa UMKM yang arus kas bersihnya negatif setelah membayar cicilan?
-- Arus kas bersih = pendapatan - HPP - biaya operasional - cicilan (per bulan).
SELECT
    nama_sektor                                              AS sektor,
    COUNT(*)                                                 AS jumlah_umkm,
    SUM(arus_kas_bersih_juta < 0)                            AS arus_kas_negatif,
    ROUND(100.0 * SUM(arus_kas_bersih_juta < 0) / COUNT(*), 1) AS persen_negatif,
    ROUND(AVG(arus_kas_bersih_juta), 2)                      AS rata_arus_kas_bersih_juta,
    ROUND(MIN(arus_kas_bersih_juta), 2)                      AS arus_kas_terendah_juta
FROM v_umkm_fitur
GROUP BY nama_sektor
UNION ALL
SELECT
    'SEMUA SEKTOR',
    COUNT(*),
    SUM(arus_kas_bersih_juta < 0),
    ROUND(100.0 * SUM(arus_kas_bersih_juta < 0) / COUNT(*), 1),
    ROUND(AVG(arus_kas_bersih_juta), 2),
    ROUND(MIN(arus_kas_bersih_juta), 2)
FROM v_umkm_fitur;
