# Catatan dataset

Dokumen ini menjelaskan asal data, semua koreksi yang dilakukan pada log aplikasi, dan isi akhir dataset. Kolom-kolomnya dijelaskan di [README](README.md).

## Sumber

Data berasal dari ekspor aplikasi Melon Segmenter (pengambilan 27 Oktober sampai 27 November 2026). Tiap pengambilan menghasilkan empat berkas (foto asli, cutout hasil segmentasi, gambar GNG, dan `metrics.json`) dan satu baris di log. Aplikasi hanya menyimpan satu polaritas per pengambilan, jadi polaritas yang belum ada dirender ulang dengan `netdensity.py` (kolom `sumber` = `python`).

## Ringkasan akhir

- 38 ID, 358 pengambilan, 716 baris (dua polaritas per pengambilan).
- Tidak ada ID yang punya dua pengambilan pada hari yang sama.
- Hari pengambilan: 28 dan 30 Okt, 2, 4, 6, 9, 11, 13, 16, 18, 20, 24, 25, dan 27 Nov.

## Perubahan terhadap data asli

Semua perubahan dilakukan sesuai keterangan pemilik data. Penentuan atas atau bawah tidak dibuktikan dari analisis gambar. Berkas asli disimpan di arsip lokal, tidak di repo ini.

### 1. Pembersihan umum
- Baris tanpa ID (uji coba `melon-1` dan salinan `(1)`) dihapus.
- ID format lama yang ikut menyerap tanggal (misalnya `R01-01-20261028`) digabung ke ID yang benar.
- HST yang kosong dilengkapi dari tanggal (1 per hari, patokan 2 Nov: HST 48 untuk R01 sampai R04 dan HST 80 untuk RX).

### 2. Koreksi label
| Pengambilan | Semula | Menjadi |
| --- | --- | --- |
| 27 Nov 13:50:39 (HST 73) | `R4-02` | `R04-02_atas` |

### 3. R05 diganti menjadi RX
Kelompok `R05` (30 Okt, `R5-01` sampai `R5-08`, 11 pengambilan) ternyata RX. `R05-0N` menjadi `RX-0N` (HST 77). Satu-satunya pengambilan `RX-05` (30 Okt 17:40:42) kemudian dihapus.

### 4. Penggabungan ID polos ke sisi atas atau bawah
| ID semula | Menjadi |
| --- | --- |
| `RX-07` | `RX-07_atas` |
| `R01-02` | `R01-02_atas` |
| `R01-02-02` | `R01-02_bawah` |
| `RX-06` | `RX-06_bawah` |

### 5. Pemindahan per pengambilan
| Pengambilan | Dari | Ke |
| --- | --- | --- |
| 28 Okt 13:51:47 dan 30 Okt 17:26:24 | `RX-03` | `RX-03_atas` |
| 28 Okt 13:50:05 dan 30 Okt 17:22:26 | `RX-03` | `RX-03_bawah` |
| 30 Okt 15:10:51 | `R01-02_atas` | `R01-02_bawah` |
| 30 Okt 16:09:19 | `R03-01` | `R03-04` |
| 28 Okt 13:17:13 | `R04-02` | `R04-02_atas` |
| 30 Okt 16:53:11 | `R04-05` | `R04-02_atas` |
| 28 Okt 13:29:47 | `R04-06` | `R04-06_atas` |
| 28 Okt 13:56:57 dan 30 Okt 17:51:02 | `RX-06_bawah` | `RX-06_atas` |

### 6. Penghapusan
| Data | Keterangan |
| --- | --- |
| `RX-07_bawah` (2, 4, 6 Nov) | dihapus |
| `RX-04` 30 Okt 17:33:01 | foto ganda, dihapus |
| `RX-07_atas` 28 Okt 13:59:56 | foto ganda, dihapus |
| `RX-05` 30 Okt 17:40:42 | dihapus |

## Hal yang perlu diketahui saat menganalisis

- **Cakupan menurun:** 33 sampai 39 ID difoto per sesi sampai 11 Nov, lalu turun menjadi 19 (16 Nov), 11 (18 Nov), dan 4 pada 27 Nov. Sebagian besar ID hanya punya sedikit titik.
- **Sumber campuran:** tiap polaritas mencampur angka aplikasi dan Python (selisih mediannya kecil, lihat README). Pisahkan dengan kolom `sumber` bila perlu.
- **HST hasil hitung:** HST untuk 27 sampai 30 Okt dihitung dari tanggal, bukan dari aplikasi.
- **Lubang hari:** `RX-03_atas` tidak difoto pada 13, 18, dan 20 Nov, dan `RX-06_atas` tidak difoto pada 13 Nov.

## Isi akhir per ID

| ID | Pengambilan | Pertama | Terakhir |
| --- | --- | --- | --- |
| `R01-01` | 8 | 2026-10-28 | 2026-11-13 |
| `R01-02_atas` | 8 | 2026-10-28 | 2026-11-13 |
| `R01-02_bawah` | 7 | 2026-10-28 | 2026-11-11 |
| `R01-03` | 8 | 2026-10-28 | 2026-11-13 |
| `R01-04` | 8 | 2026-10-28 | 2026-11-13 |
| `R01-05` | 8 | 2026-10-28 | 2026-11-13 |
| `R01-06` | 8 | 2026-10-28 | 2026-11-13 |
| `R02-01` | 8 | 2026-10-28 | 2026-11-13 |
| `R02-02` | 8 | 2026-10-28 | 2026-11-13 |
| `R02-03` | 8 | 2026-10-28 | 2026-11-13 |
| `R02-04` | 8 | 2026-10-28 | 2026-11-13 |
| `R02-05` | 8 | 2026-10-28 | 2026-11-13 |
| `R02-06` | 8 | 2026-10-28 | 2026-11-13 |
| `R03-01` | 8 | 2026-10-28 | 2026-11-13 |
| `R03-02` | 13 | 2026-10-28 | 2026-11-25 |
| `R03-03` | 13 | 2026-10-28 | 2026-11-25 |
| `R03-04` | 13 | 2026-10-28 | 2026-11-25 |
| `R03-05` | 9 | 2026-10-28 | 2026-11-16 |
| `R03-06` | 13 | 2026-10-28 | 2026-11-25 |
| `R04-01` | 13 | 2026-10-28 | 2026-11-25 |
| `R04-02` | 9 | 2026-10-28 | 2026-11-16 |
| `R04-02_atas` | 14 | 2026-10-28 | 2026-11-27 |
| `R04-03` | 9 | 2026-10-28 | 2026-11-16 |
| `R04-04` | 9 | 2026-10-28 | 2026-11-16 |
| `R04-05` | 8 | 2026-10-28 | 2026-11-13 |
| `R04-06` | 14 | 2026-10-28 | 2026-11-27 |
| `R04-06_atas` | 10 | 2026-10-28 | 2026-11-25 |
| `R04-07` | 7 | 2026-10-28 | 2026-11-13 |
| `RX-01` | 5 | 2026-10-28 | 2026-11-06 |
| `RX-02` | 14 | 2026-10-28 | 2026-11-27 |
| `RX-03_atas` | 10 | 2026-10-28 | 2026-11-25 |
| `RX-03_bawah` | 7 | 2026-10-28 | 2026-11-11 |
| `RX-04` | 10 | 2026-10-28 | 2026-11-18 |
| `RX-06_atas` | 8 | 2026-10-28 | 2026-11-16 |
| `RX-06_bawah` | 9 | 2026-10-28 | 2026-11-16 |
| `RX-07_atas` | 14 | 2026-10-28 | 2026-11-27 |
| `RX-08` | 8 | 2026-10-28 | 2026-11-13 |
| `RX-09` | 8 | 2026-10-28 | 2026-11-16 |
