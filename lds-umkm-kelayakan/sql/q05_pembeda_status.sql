-- Q05 (diagnostik): Indikator keuangan apa yang paling membedakan UMKM sehat dan berisiko?
-- Jika rata-rata kedua kelompok hampir sama, indikator itu kurang berguna sebagai pembeda.
SELECT
    status_kesehatan                                         AS status,
    COUNT(*)                                                 AS jumlah_umkm,
    ROUND(AVG(margin) * 100, 1)                              AS rata_margin_persen,
    ROUND(AVG(rasio_cicilan) * 100, 1)                       AS rata_cicilan_persen_pendapatan,
    ROUND(AVG(dscr), 2)                                      AS rata_dscr,
    ROUND(AVG(arus_kas_bersih_juta), 2)                      AS rata_arus_kas_bersih_juta,
    ROUND(AVG(bulan_kas_bertahan), 2)                        AS rata_bulan_kas_bertahan,
    ROUND(AVG(saldo_kas_juta), 1)                            AS rata_saldo_kas_juta,
    ROUND(AVG(lama_usaha_bulan), 1)                          AS rata_lama_usaha_bulan
FROM v_umkm_fitur
GROUP BY status_kesehatan
ORDER BY status_kesehatan DESC;
