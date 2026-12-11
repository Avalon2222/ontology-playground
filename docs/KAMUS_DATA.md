# 📒 Kamus data · Ontology Playground

Dibuat otomatis dari isi folder `data/` pada 11 Des 2026 20:06 WIB dengan `python -m src.kamus_data`. 10 berkas data, 87 kolom, 1.454 baris. Jenis kolom: 12 angka bulat, 5 angka desimal, 5 tanggal, 28 kategori, 37 teks.

| Berkas | Baris | Kolom | Jenis kolom |
|---|---:|---:|---|
| `insiden.csv` | 90 | 8 | 1 angka bulat, 1 tanggal, 2 kategori, 4 teks |
| `kapal.csv` | 63 | 9 | 3 angka bulat, 3 kategori, 3 teks |
| `komoditas.csv` | 21 | 8 | 1 angka bulat, 4 kategori, 3 teks |
| `komoditas_provinsi.csv` | 69 | 3 | 1 angka bulat, 2 teks |
| `pelabuhan.csv` | 42 | 10 | 2 angka desimal, 3 kategori, 5 teks |
| `pelayaran.csv` | 520 | 11 | 2 angka bulat, 2 tanggal, 2 kategori, 5 teks |
| `pelayaran_lengkap.csv` | 520 | 18 | 3 angka bulat, 2 tanggal, 8 kategori, 5 teks |
| `perusahaan.csv` | 37 | 10 | 1 angka bulat, 5 kategori, 4 teks |
| `perusahaan_komoditas.csv` | 54 | 2 | 2 teks |
| `provinsi.csv` | 38 | 8 | 3 angka desimal, 1 kategori, 4 teks |

## `insiden.csv`

90 baris · 8 kolom

| Kolom | Jenis | Terisi | Unik | Min | Maks | Contoh |
|---|---|---:|---:|---|---|---|
| `id` | teks | 90 | 90 |  |  | INS-001 · INS-002 · INS-003 |
| `kapal_id` | teks | 90 | 43 |  |  | KPL-012 · KPL-048 · KPL-041 |
| `pelabuhan_id` | teks | 90 | 29 |  |  | IDSUB · IDSOQ · PHMNL |
| `pelayaran_id` | teks | 90 | 76 |  |  | VOY-0364 · VOY-0019 · VOY-0296 |
| `tanggal` | tanggal | 90 | 75 | 2024-01-22 | 2026-11-03 | 2024-01-22 · 2024-01-29 · 2024-02-04 |
| `jenis` | kategori | 90 | 6 |  |  | inspeksi PSC dengan temuan · keterlambatan bongkar muat > 48 jam · dokumen muatan tidak lengkap |
| `tingkat` | kategori | 90 | 3 |  |  | sedang · rendah · tinggi |
| `hari_tertahan` | angka bulat | 90 | 18 | 1 | 21 | 2 · 19 · 3 |

## `kapal.csv`

63 baris · 9 kolom

| Kolom | Jenis | Terisi | Unik | Min | Maks | Contoh |
|---|---|---:|---:|---|---|---|
| `id` | teks | 63 | 63 |  |  | KPL-001 · KPL-002 · KPL-003 |
| `nama` | teks | 63 | 63 |  |  | MV Celebes Sentosa 8 · MV Bahari Sentosa 8 · MV Sawu Express |
| `alias` | teks | 63 | 63 |  |  | Celebes Sentosa 8 · Bahari Sentosa 8 · Sawu Express |
| `jenis` | kategori | 63 | 6 |  |  | bulk carrier · tanker · kapal kontainer |
| `bendera` | kategori | 63 | 7 |  |  | Indonesia · Singapura · Hong Kong |
| `dwt` | angka bulat | 63 | 62 | 9100 | 106200 | 14000 · 27200 · 40300 |
| `panjang_m` | angka bulat | 63 | 55 | 56 | 240 | 62 · 88 · 112 |
| `tahun_dibangun` | angka bulat | 63 | 26 | 1998 | 2023 | 2000 · 2016 · 2002 |
| `pemilik_id` | kategori | 63 | 17 |  |  | pt_nbc · meridian · pt_kei |

## `komoditas.csv`

21 baris · 8 kolom

| Kolom | Jenis | Terisi | Unik | Min | Maks | Contoh |
|---|---|---:|---:|---|---|---|
| `id` | teks | 21 | 21 |  |  | batu_bara · cpo · nikel |
| `nama` | teks | 21 | 21 |  |  | Batu bara · Minyak kelapa sawit (CPO) · Bijih nikel dan feronikel |
| `alias` | teks | 21 | 21 |  |  | coal\|batubara · sawit\|palm oil\|kelapa sawit · nickel\|feronikel |
| `kategori` | kategori | 21 | 8 |  |  | energi · perkebunan · industri |
| `hs_bab` | angka bulat | 21 | 16 | 3 | 87 | 27 · 15 · 26 |
| `moda` | kategori | 21 | 6 |  |  | curah kering · kontainer · curah cair |
| `arah` | kategori | 21 | 4 |  |  | ekspor · domestik · impor |
| `satuan` | kategori | 21 | 2 |  |  | ton · unit |

## `komoditas_provinsi.csv`

69 baris · 3 kolom

| Kolom | Jenis | Terisi | Unik | Min | Maks | Contoh |
|---|---|---:|---:|---|---|---|
| `komoditas_id` | teks | 69 | 21 |  |  | batu_bara · cpo · nikel |
| `provinsi_id` | teks | 69 | 28 |  |  | ID-KI · ID-KS · ID-SS |
| `peringkat` | angka bulat | 69 | 7 | 1 | 7 | 1 · 2 · 3 |

## `pelabuhan.csv`

42 baris · 10 kolom

| Kolom | Jenis | Terisi | Unik | Min | Maks | Contoh |
|---|---|---:|---:|---|---|---|
| `id` | teks | 42 | 42 |  |  | IDJKT · IDSUB · IDBLW |
| `nama` | teks | 42 | 42 |  |  | Tanjung Priok · Tanjung Perak · Belawan |
| `alias` | teks | 22 (52.4%) | 22 |  |  | Priok · Perak\|Surabaya · Medan |
| `kota` | teks | 42 | 42 |  |  | Jakarta Utara · Surabaya · Medan |
| `negara` | kategori | 42 | 12 |  |  | Indonesia · Tiongkok · Belanda |
| `provinsi_id` | teks | 30 (71.4%) | 27 |  |  | ID-JK · ID-JI · ID-SU |
| `operator_id` | kategori | 30 (71.4%) | 7 |  |  | pelindo_r4 · pelindo_r3 · pelindo_r2 |
| `kelas` | kategori | 42 | 4 |  |  | hub internasional · pengumpul · utama |
| `lat` | angka desimal | 42 | 42 | -10.2 | 51.95 | -6.1 · -7.2 · 3.78 |
| `lon` | angka desimal | 42 | 42 | 4.13 | 140.72 | 106.88 · 112.73 · 98.68 |

## `pelayaran.csv`

520 baris · 11 kolom

| Kolom | Jenis | Terisi | Unik | Min | Maks | Contoh |
|---|---|---:|---:|---|---|---|
| `id` | teks | 520 | 520 |  |  | VOY-0001 · VOY-0002 · VOY-0003 |
| `kapal_id` | teks | 520 | 61 |  |  | KPL-041 · KPL-054 · KPL-038 |
| `asal_id` | teks | 520 | 32 |  |  | IDPTB · VNSGN · IDMAK |
| `tujuan_id` | teks | 520 | 25 |  |  | IDSRG · IDSUB · CNSHA |
| `komoditas_id` | teks | 520 | 21 |  |  | semen · beras · ikan |
| `pengirim_id` | kategori | 520 | 19 |  |  | pt_borneo · pt_nikel · pt_sawit |
| `berangkat` | tanggal | 520 | 412 | 2024-01-01 | 2026-12-14 | 2025-10-11 · 2026-07-10 · 2025-08-08 |
| `tiba` | tanggal | 520 | 417 | 2024-01-05 | 2026-12-21 | 2025-10-14 · 2026-07-17 · 2025-08-16 |
| `muatan` | angka bulat | 520 | 382 | 850 | 95900 | 76400 · 61400 · 21400 |
| `jarak_km` | angka bulat | 520 | 265 | 13 | 16113 | 364 · 2633 · 5060 |
| `status` | kategori | 520 | 3 |  |  | selesai · dijadwalkan · berlayar |

## `pelayaran_lengkap.csv`

520 baris · 18 kolom

| Kolom | Jenis | Terisi | Unik | Min | Maks | Contoh |
|---|---|---:|---:|---|---|---|
| `id` | teks | 520 | 520 |  |  | VOY-0001 · VOY-0002 · VOY-0003 |
| `berangkat` | tanggal | 520 | 412 | 2024-01-01 | 2026-12-14 | 2025-10-11 · 2026-07-10 · 2025-08-08 |
| `tiba` | tanggal | 520 | 417 | 2024-01-05 | 2026-12-21 | 2025-10-14 · 2026-07-17 · 2025-08-16 |
| `status` | kategori | 520 | 3 |  |  | selesai · dijadwalkan · berlayar |
| `kapal` | teks | 520 | 61 |  |  | MV Seram Jaya · MV Golden Star · MV Semeru Samudra 3 |
| `jenis_kapal` | kategori | 520 | 6 |  |  | bulk carrier · tanker · kapal kontainer |
| `bendera` | kategori | 520 | 7 |  |  | Indonesia · Singapura · Hong Kong |
| `dwt` | angka bulat | 520 | 60 | 9100 | 106200 | 82100 · 93900 · 33200 |
| `pemilik` | kategori | 520 | 17 |  |  | PT Nusantara Bulk Carriers · PT Kontainer Ekspres Indonesia · PT Mahakam Logistik Maritim |
| `asal` | teks | 520 | 32 |  |  | Patimban · Ho Chi Minh City · Makassar |
| `negara_asal` | kategori | 520 | 6 |  |  | Indonesia · Malaysia · Thailand |
| `tujuan` | teks | 520 | 25 |  |  | Tanjung Emas · Tanjung Perak · Shanghai |
| `negara_tujuan` | kategori | 520 | 12 |  |  | Indonesia · Tiongkok · Jepang |
| `komoditas` | teks | 520 | 21 |  |  | Semen · Beras · Ikan dan udang beku |
| `kategori_komoditas` | kategori | 520 | 8 |  |  | energi · perkebunan · mineral |
| `pengirim` | kategori | 520 | 19 |  |  | PT Borneo Energi Tambang · PT Nikel Celebes Mandiri · PT Sawit Andalas Makmur |
| `muatan` | angka bulat | 520 | 382 | 850 | 95900 | 76400 · 61400 · 21400 |
| `jarak_km` | angka bulat | 520 | 265 | 13 | 16113 | 364 · 2633 · 5060 |

## `perusahaan.csv`

37 baris · 10 kolom

| Kolom | Jenis | Terisi | Unik | Min | Maks | Contoh |
|---|---|---:|---:|---|---|---|
| `id` | teks | 37 | 37 |  |  | pelindo · pelindo_r1 · pelindo_r2 |
| `nama` | teks | 37 | 37 |  |  | PT Pelabuhan Indonesia (Persero) · Pelindo Regional 1 · Pelindo Regional 2 |
| `alias` | teks | 37 | 37 |  |  | Pelindo · Pelindo 1\|Pelindo I · Pelindo 2\|Pelindo II |
| `jenis` | kategori | 37 | 11 |  |  | pelayaran · operator pelabuhan · tambang |
| `kepemilikan` | kategori | 37 | 5 |  |  | swasta · BUMN · asing |
| `negara` | kategori | 37 | 4 |  |  | Indonesia · Hong Kong · Jepang |
| `provinsi_id` | kategori | 34 (91.9%) | 16 |  |  | ID-JK · ID-JI · ID-JB |
| `induk_id` | kategori | 10 (27%) | 5 |  |  | pelindo · grp_khatulistiwa · nmh |
| `tahun_berdiri` | angka bulat | 37 | 27 | 1971 | 2021 | 1992 · 2021 · 1971 |
| `deskripsi` | teks | 37 | 37 |  |  | BUMN operator pelabuhan hasil merger Pe… · Unit regional Pelindo untuk Sumatra bag… · Unit regional Pelindo untuk Jakarta, Su… |

## `perusahaan_komoditas.csv`

54 baris · 2 kolom

| Kolom | Jenis | Terisi | Unik | Min | Maks | Contoh |
|---|---|---:|---:|---|---|---|
| `perusahaan_id` | teks | 54 | 27 |  |  | pt_skl · pt_bauksit · pt_nbc |
| `komoditas_id` | teks | 54 | 21 |  |  | garmen · elektronik · ikan |

## `provinsi.csv`

38 baris · 8 kolom

| Kolom | Jenis | Terisi | Unik | Min | Maks | Contoh |
|---|---|---:|---:|---|---|---|
| `id` | teks | 38 | 38 |  |  | ID-AC · ID-SU · ID-SB |
| `nama` | teks | 38 | 38 |  |  | Aceh · Sumatera Utara · Sumatera Barat |
| `alias` | teks | 24 (63.2%) | 24 |  |  | NAD\|Nanggroe Aceh Darussalam · Sumut · Sumbar |
| `pulau` | kategori | 38 | 7 |  |  | Sumatra · Jawa · Papua |
| `ibu_kota` | teks | 38 | 38 |  |  | Banda Aceh · Medan · Padang |
| `lat` | angka desimal | 38 | 38 | -10.18 | 5.55 | 5.55 · 3.59 · -0.95 |
| `lon` | angka desimal | 38 | 38 | 95.32 | 140.72 | 95.32 · 98.67 · 100.35 |
| `penduduk_juta` | angka desimal | 38 | 31 | 0.5 | 49.9 | 5.5 · 15.4 · 5.8 |
