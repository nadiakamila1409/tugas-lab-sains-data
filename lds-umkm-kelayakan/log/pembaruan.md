# Log pembaruan data

Satu baris per pembaruan (ditulis otomatis oleh `etl/perbarui.py`). Penanggung jawab data menambahkan tindakan pada baris PERINGATAN.

| waktu (WIB) | baris baru | ganda | kosong | MAE model | MAE baseline | status |
|---|---|---|---|---|---|---|
| 2026-12-13 19.46 | 24 | - | - | - | - | PERINGATAN: data/masuk/kredit_umkm.csv masih kosong, data tidak dimuat |
| 2026-12-13 21.40 | 2756 | 0 | 0,00% | - | - | OK (BI SEKI gagal diunduh otomatis: Gagal terhubung ke https://www.bi.go.id/SEKI/tabel/TABEL1_26.xls: [Errno 104] Connection reset by peer; KUNCI_API belum diatur; data BPS tidak ditarik; model dilatih (data s.d. 2026-10); saran: aturan cadangan (KUNCI_AI belum diatur)) |
| 2026-12-13 22.29 | 0 | 0 | 0,00% | - | - | OK (KUNCI_API belum diatur; data BPS tidak ditarik; saran: aturan cadangan (AI gagal: AI menjawab HTTP 404)) |
| 2026-12-13 23.02 | 0 | 0 | 0,00% | - | - | OK (KUNCI_API belum diatur; data BPS tidak ditarik; saran: aturan cadangan (AI gagal: AI menjawab HTTP 503)) |
| 2026-12-13 23.19 | 0 | 0 | 0,00% | - | - | OK (KUNCI_API belum diatur; data BPS tidak ditarik; saran: gemini-flash-latest) |
| 2026-12-14 06.52 | 0 | 0 | 0,00% | - | - | OK (KUNCI_API belum diatur; data BPS tidak ditarik; saran: gemini-flash-latest) |
