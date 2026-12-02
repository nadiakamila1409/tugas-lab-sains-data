-- View fitur turunan. Definisi rumus (semua per bulan, juta rupiah):
--   laba_usaha        = pendapatan - HPP - biaya operasional
--   arus_kas_bersih   = laba_usaha - cicilan utang
--   margin            = laba_usaha / pendapatan
--   rasio_cicilan     = cicilan utang / pendapatan
--   dscr              = laba_usaha / cicilan utang   (NULL bila tidak ada cicilan)
--   bulan_kas_bertahan = saldo kas / (HPP + biaya operasional + cicilan)

CREATE VIEW v_umkm_fitur AS
SELECT
    u.id_umkm,
    s.nama_sektor,
    u.pendapatan_bulanan_juta,
    u.hpp_juta,
    u.biaya_operasional_juta,
    u.cicilan_utang_juta,
    u.saldo_kas_juta,
    u.lama_usaha_bulan,
    u.status_kesehatan,
    (u.pendapatan_bulanan_juta - u.hpp_juta - u.biaya_operasional_juta)              AS laba_usaha_juta,
    (u.pendapatan_bulanan_juta - u.hpp_juta - u.biaya_operasional_juta
        - u.cicilan_utang_juta)                                                      AS arus_kas_bersih_juta,
    (u.pendapatan_bulanan_juta - u.hpp_juta - u.biaya_operasional_juta)
        / u.pendapatan_bulanan_juta                                                  AS margin,
    u.cicilan_utang_juta / u.pendapatan_bulanan_juta                                 AS rasio_cicilan,
    CASE WHEN u.cicilan_utang_juta > 0
         THEN (u.pendapatan_bulanan_juta - u.hpp_juta - u.biaya_operasional_juta)
              / u.cicilan_utang_juta END                                             AS dscr,
    u.saldo_kas_juta
        / (u.hpp_juta + u.biaya_operasional_juta + u.cicilan_utang_juta)             AS bulan_kas_bertahan,
    CASE
        WHEN u.lama_usaha_bulan < 24  THEN '1. < 2 tahun'
        WHEN u.lama_usaha_bulan < 60  THEN '2. 2-4 tahun'
        WHEN u.lama_usaha_bulan < 96  THEN '3. 5-7 tahun'
        ELSE                               '4. >= 8 tahun'
    END                                                                              AS kelompok_lama_usaha
FROM umkm u
JOIN dim_sektor s USING (sektor_id);

-- Diagnosis penyebab utama: dasar untuk keputusan "perlu pendampingan dulu".
-- Ambang diambil dari tabel param_ambang.
CREATE VIEW v_umkm_diagnosis AS
SELECT
    f.*,
    CASE WHEN f.margin < (SELECT nilai FROM param_ambang WHERE nama = 'margin_min')
         THEN 1 ELSE 0 END                                                           AS flag_margin_tipis,
    CASE WHEN f.rasio_cicilan > (SELECT nilai FROM param_ambang WHERE nama = 'rasio_cicilan_maks')
         THEN 1 ELSE 0 END                                                           AS flag_cicilan_berat,
    CASE WHEN f.dscr IS NOT NULL
          AND f.dscr < (SELECT nilai FROM param_ambang WHERE nama = 'dscr_min')
         THEN 1 ELSE 0 END                                                           AS flag_dscr_rendah,
    CASE WHEN f.arus_kas_bersih_juta < 0 THEN 1 ELSE 0 END                           AS flag_arus_kas_negatif,
    CASE WHEN f.bulan_kas_bertahan < (SELECT nilai FROM param_ambang WHERE nama = 'bulan_kas_min')
         THEN 1 ELSE 0 END                                                           AS flag_kas_tipis
FROM v_umkm_fitur f;
