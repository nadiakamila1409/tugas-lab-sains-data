-- Q04 (deskriptif): Berapa bulan saldo kas UMKM mampu menutup biaya (HPP + operasional + cicilan)?
SELECT
    CASE
        WHEN bulan_kas_bertahan < 1 THEN '1. kurang dari 1 bulan'
        WHEN bulan_kas_bertahan < 2 THEN '2. 1 sampai < 2 bulan'
        WHEN bulan_kas_bertahan < 3 THEN '3. 2 sampai < 3 bulan'
        ELSE                             '4. 3 bulan atau lebih'
    END                                                      AS kelompok_kas_bertahan,
    COUNT(*)                                                 AS jumlah_umkm,
    SUM(status_kesehatan = 'Sehat / Layak Kredit')           AS jumlah_sehat,
    SUM(status_kesehatan = 'Berisiko Likuiditas')            AS jumlah_berisiko,
    ROUND(100.0 * SUM(status_kesehatan = 'Berisiko Likuiditas') / COUNT(*), 1) AS persen_berisiko
FROM v_umkm_fitur
GROUP BY kelompok_kas_bertahan
ORDER BY kelompok_kas_bertahan;
