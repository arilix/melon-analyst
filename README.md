# melon-analyst

Analisis deret waktu (time series) kerapatan net pada buah melon, dari data aplikasi Melon Segmenter. Pengambilan foto dilakukan 27 Oktober sampai 27 November 2026 pada 45 ID plot (`R01-01` sampai `R04-06`, `RX-01` sampai `RX-09`; ID dengan posisi diberi akhiran `_atas` atau `_bawah`).

## Isi repo

```
LICENSE                      lisensi MIT
requirements.txt             versi paket Python yang dipakai
netdensity.py                port Python analisis net (NetDensityAnalyzer + DBL-GNG), dipakai lengkapi_polaritas
fokus_id/                    satu notebook fokus per ID (45), mis. R04-02_atas_fokus.ipynb
fokus_kelompok/              satu notebook fokus per kelompok (R01, R02, R03, R04, RX)
notebooks/
  plot_per_id.ipynb          grafik time series per ID (light vs dark), rasio corak/celah, dan perbandingan per kelompok
  lengkapi_polaritas.ipynb   render ulang polaritas yang belum ada (butuh data lokal, lihat di bawah)
data/
  density_log.csv                 log dari aplikasi (364 baris; HST dilengkapi, tanpa data tanpa ID)
  density_timeseries.csv          log yang sama, ID diseragamkan dan diurutkan per ID lalu waktu
  timeseries_dua_polaritas.csv    hasil akhir: tiap pengambilan punya baris light dan dark (728 baris)
  validasi_port_vs_aplikasi.csv   selisih angka render ulang Python terhadap aplikasi
  rasio_corak_celah.csv           rasio light/dark pada data_fraction per pengambilan (dibuat plot_per_id.ipynb)
```

## Latar belakang: polaritas

Aplikasi menganalisis tiap foto dengan **satu** polaritas:

| Tanggal | Polaritas aplikasi |
| --- | --- |
| 27 Okt sampai 4 Nov | `light` (net lebih terang dari kulit) |
| 6 Nov sampai 27 Nov | `dark` (net lebih gelap dari kulit) |

Karena polaritas berganti di tengah pengamatan, deret waktu dari log aplikasi tidak bisa dibandingkan langsung. `lengkapi_polaritas.ipynb` melengkapinya: polaritas yang belum ada dirender ulang dari cutout hasil segmentasi (`*_segmented.png`). Polaritas yang sudah ada di aplikasi dipakai apa adanya dan tidak dirender ulang. Hasilnya, setiap ID punya deret waktu lengkap untuk `light` dan untuk `dark`.

## Makna kedua polaritas

- `light` mengukur **corak**: kepadatan net itu sendiri.
- `dark` mengukur **celah** di antara corak.

Porsi area keduanya hampir saling melengkapi (`data_fraction_of_roi` light + dark bernilai median 0,91), jadi keduanya dua ukuran berbeda dari struktur yang sama, bukan satu ukuran dengan dua versi. Akibatnya `stroke_width_px` pada `dark` menurun seiring waktu (celah menyempit) sementara pada `light` hampir tetap. `rasio_corak_celah` (`light / dark` pada `data_fraction_of_roi`) naik bila corak makin rapat dibanding celah.

## Kolom `timeseries_dua_polaritas.csv`

| Kolom | Arti |
| --- | --- |
| `id` | ID plot |
| `tanggal`, `jam` | waktu pengambilan (jam dalam format `HHMMSS`) |
| `hst` | hari setelah tanam, mis. `HST59` |
| `stem` | awalan nama berkas gambar pengambilan tersebut |
| `polaritas` | `light` atau `dark` |
| `sumber` | `aplikasi` (angka dari aplikasi) atau `python` (hasil render ulang) |
| `node_count`, `pruned_edge_count` | jumlah node dan sisi graf GNG setelah pemangkasan |
| `roi_area_px` | luas area analisis (piksel) |
| `branch_density`, `length_density` | kerapatan cabang dan panjang net |
| `data_fraction_of_roi` | porsi ROI yang ditandai sebagai net |
| `stroke_width_px` | lebar garis net (piksel) |
| `d_eq` | diameter ekuivalen hasil normalisasi (piksel) |
| `mean_l`, `mean_a`, `mean_b` | rata-rata warna Lab |

Koreksi data: pengambilan R04-02 pada 27 Nov pukul 13:50 (HST 73) semula tercatat sebagai `R4-02`, seharusnya `R04-02_atas`, dan sudah dikoreksi di semua berkas. Data uji coba tanpa ID dihapus. Kelompok `R05` (30 Okt, `R5-01` sampai `R5-08`) ternyata RX, jadi diganti menjadi `RX-01` sampai `RX-08`.

HST untuk pengambilan 27 sampai 30 Okt dihitung dari tanggal (1 per hari, patokan 2 Nov: HST 48 untuk R01 sampai R04 dan HST 80 untuk RX). Pengambilan 30 Okt yang di aplikasi tercatat `R5-01` sampai `R5-08` sebenarnya kelompok RX, jadi diganti menjadi `RX-01` sampai `RX-08` (HST 77).

## Notebook fokus

- `fokus_id/<ID>_fokus.ipynb`: tabel ringkas, time series `light` vs `dark`, rasio corak/celah, perubahan relatif, dan galeri foto untuk satu ID.
- `fokus_kelompok/<kelompok>_fokus.ipynb`: rata-rata kelompok, semua ID per metrik, rasio corak/celah, perubahan awal ke akhir per ID, dan galeri foto terbaru tiap ID.

Grafik dan tabelnya dibuat dari `data/timeseries_dua_polaritas.csv`, jadi bisa dijalankan dari repo. Bagian galeri membutuhkan folder foto `TimeSeries_Polaritas/` di root; foldernya tidak ada di repo, sehingga output galeri hanya disertakan untuk `R04-02_atas_fokus.ipynb` dan dikosongkan di notebook lain (galeri akan terisi bila dijalankan di komputer yang punya folder fotonya).

Garis GNG hasil render Python memakai gaya aplikasi: garis merah dengan outline hitam, pengali ketebalan `THICKNESS = 1.3` di `lengkapi_polaritas.ipynb`.

## Menjalankan notebook

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python -m ipykernel install --user --name melon --display-name "Python (melon)"
jupyter lab
```

- `notebooks/plot_per_id.ipynb`, `fokus_id/*.ipynb`, dan `fokus_kelompok/*.ipynb` membaca `data/timeseries_dua_polaritas.csv` dan bisa dijalankan dari root repo atau dari foldernya sendiri.
- `plot_per_id.ipynb` menyimpan grafik ke `plots/<ID>.png`, `plots/rasio/`, dan `plots/kelompok/` (folder `plots/` tidak ikut repo, dibuat saat notebook dijalankan).
- `lengkapi_polaritas.ipynb` hanya bisa dijalankan bila folder foto tersedia (lihat bagian terakhir).

## Catatan akurasi

Deret tiap polaritas mencampur angka aplikasi dan angka Python. Pada 60 foto acak (polaritas yang sama), median selisih mutlak angka Python terhadap aplikasi: `length_density` 1,3%, `stroke_width_px` 1,3%, `branch_density` 3,5% (persentil 90: 7,5%), `data_fraction_of_roi` dan warna Lab di bawah 0,05%. `branch_density` paling kasar karena berupa hitungan diskret, jadi `length_density` lebih aman sebagai metrik utama. Gunakan kolom `sumber` untuk memisahkan keduanya bila perlu. Rinciannya ada di `data/validasi_port_vs_aplikasi.csv`.

## Tentang `lengkapi_polaritas.ipynb`

Notebook ini memakai `netdensity.py` (port Python dari analisis net aplikasi, ada di repo ini) dan membaca gambar cutout dari folder `TimeSeries/`. Folder gambar itu tidak ada di repo (ukurannya sekitar 7 GB), jadi notebook ini mendokumentasikan cara data dibuat dan hanya bisa dijalankan ulang jika folder `TimeSeries/` tersedia di root. Dependensinya (`numpy`, `scipy`, `numba`, `pillow`) sudah tercakup di `requirements.txt` (`numpy` dan `pillow` ikut terpasang bersama pandas dan matplotlib). Berkas uji coba tanpa ID (`melon-1`) dan salinan `(1)` tidak diikutkan.

## Lisensi

Dirilis di bawah [lisensi MIT](LICENSE).
