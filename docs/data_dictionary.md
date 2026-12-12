# Kamus Data (Data Dictionary)

## 1. Gambaran Umum Dataset

| Atribut | Keterangan |
|---|---|
| Nama Dataset | Vehicle Telemetry for Driver Behavior Analysis |
| File Sumber | Driver_Behavior.csv |
| Format File | CSV |
| Jumlah Baris | 30.000 |
| Jumlah Kolom | 11 |
| Variabel Target | behavior_label |
| Jenis Klasifikasi | Klasifikasi Multikelas |

Dokumentasi ini menjelaskan nama kolom, tipe data,
deskripsi, satuan pengukuran, dan fungsi setiap atribut
yang terdapat dalam dataset.

## 2. Definisi Setiap Kolom

### 2.1 Dinamika Kendaraan

| Kolom | Tipe Data | Deskripsi | Satuan |
|---|---|---|---|
| speed_kmph | FLOAT64 | Kecepatan kendaraan | km/jam |
| accel_x | FLOAT64 | Percepatan pada sumbu X | Perlu diverifikasi |
| accel_y | FLOAT64 | Percepatan pada sumbu Y | Perlu diverifikasi |
| steering_angle | FLOAT64 | Sudut kemudi kendaraan | Perlu diverifikasi |

### 2.2 Sistem Kendali Kendaraan

| Kolom | Tipe Data | Deskripsi | Satuan/Skala |
|---|---|---|---|
| brake_pressure | FLOAT64 | Indikator tekanan pengereman | Perlu diverifikasi |
| throttle | FLOAT64 | Indikator posisi throttle | Perlu diverifikasi |

### 2.3 Konteks Berkendara

| Kolom | Tipe Data | Deskripsi | Satuan/Skala |
|---|---|---|---|
| lane_deviation | FLOAT64 | Indikator penyimpangan kendaraan dari jalur | Perlu diverifikasi |
| phone_usage | INT64 | Indikator penggunaan ponsel | Biner 0/1 |
| headway_distance | FLOAT64 | Jarak terhadap kendaraan di depan | Perlu diverifikasi |
| reaction_time | FLOAT64 | Waktu reaksi pengemudi | Perlu diverifikasi |

### 2.4 Variabel Target

| Kolom | Tipe Data | Deskripsi |
|---|---|---|
| behavior_label | OBJECT/STRING | Kategori perilaku pengemudi |

Kategori yang terdapat pada variabel target:

- Safe: perilaku berkendara aman.
- Aggressive: perilaku berkendara agresif.
- Distracted: perilaku berkendara yang terdistraksi.

## 3. Statistik Nilai Numerik yang Teramati

Nilai berikut diperoleh dari pemeriksaan awal terhadap
file Driver_Behavior.csv.

Rentang tersebut merupakan nilai minimum dan maksimum
yang teramati dalam dataset, bukan batas fisik sensor
yang telah tersertifikasi.

| Kolom | Minimum | Maksimum |
|---|---:|---:|
| speed_kmph | 20,000000 | 118,439831 |
| accel_x | -0,949617 | 5,308924 |
| accel_y | -0,479718 | 1,664605 |
| brake_pressure | 0,003128 | 99,994365 |
| steering_angle | -59,989984 | 53,426806 |
| throttle | 20,001444 | 99,994762 |
| lane_deviation | 0,000001 | 2,425784 |
| phone_usage | 0 | 1 |
| headway_distance | 5,004359 | 49,998924 |
| reaction_time | 0,400008 | 1,999885 |

## 4. Distribusi Kelas Target

| Kategori Perilaku | Jumlah Data | Persentase |
|---|---:|---:|
| Safe | 10.000 | 33,33% |
| Aggressive | 10.000 | 33,33% |
| Distracted | 10.000 | 33,33% |
| Total | 30.000 | 100% |

Ketiga kategori perilaku memiliki jumlah data yang sama,
sehingga distribusi kelas target dalam dataset tergolong
seimbang.

## 5. Pengelompokan Atribut

| Kategori | Atribut |
|---|---|
| Dinamika Kendaraan | speed_kmph, accel_x, accel_y, steering_angle |
| Sistem Kendali Kendaraan | brake_pressure, throttle |
| Konteks Berkendara | lane_deviation, phone_usage, headway_distance, reaction_time |
| Variabel Target | behavior_label |

## 6. Rencana Feature Engineering

Pada tahap transformasi, beberapa fitur turunan direncanakan
untuk menghasilkan informasi tambahan dari atribut sumber.

| Fitur Turunan | Rumus/Definisi | Tujuan |
|---|---|---|
| speed_mps | speed_kmph / 3.6 | Mengubah kecepatan dari km/jam menjadi m/s |
| time_headway_sec | headway_distance / speed_mps | Memperkirakan waktu antara kendaraan |
| total_g_force | sqrt(accel_x^2 + accel_y^2) / 9.80665 | Memperkirakan besar percepatan dalam satuan g |
| speed_category | Pengelompokan berdasarkan speed_kmph | Mengelompokkan observasi berdasarkan kategori kecepatan |

Asumsi perhitungan:

1. Perhitungan total_g_force memerlukan accel_x dan
   accel_y dalam satuan m/s².

2. Perhitungan time_headway_sec memerlukan
   headway_distance dalam meter dan speed_mps bernilai positif.

3. Batas kategori speed_category perlu ditentukan
   berdasarkan pertimbangan analitis dan didokumentasikan
   sebelum implementasi.

4. Satuan dan definisi seluruh atribut sensor harus
   diverifikasi berdasarkan dokumentasi dataset asli.

## 7. Hasil Pengamatan Kualitas Data Awal

Berdasarkan pemeriksaan awal file sumber:

- Jumlah baris: 30.000.
- Jumlah kolom: 11.
- Nilai kosong: 0.
- Duplikasi baris penuh: 0.
- phone_usage memiliki nilai biner 0 dan 1.
- behavior_label memiliki tiga kategori berbeda.
- Setiap kategori perilaku memiliki 10.000 baris.

Pemeriksaan ini merupakan profiling awal dan belum
menggantikan validasi kualitas data pada pipeline.

## 8. Pertimbangan Validasi Kualitas Data

Aturan validasi yang direncanakan meliputi:

- Seluruh kolom wajib harus tersedia.
- Atribut numerik harus memiliki tipe data yang sesuai.
- Nilai numerik harus berupa angka yang valid dan terbatas.
- phone_usage hanya boleh berisi nilai 0 atau 1.
- behavior_label harus termasuk kategori yang diterima.
- Batas fisik sensor harus didasarkan pada satuan dan
  definisi pengukuran yang telah diverifikasi.
- Data tidak valid harus disimpan dalam karantina
  bersama rejection_reason.

## 9. Keterbatasan Dataset

1. Dataset tidak menyediakan identitas pengemudi.
2. Dataset tidak menyediakan identitas kendaraan.
3. Dataset tidak menyediakan timestamp pengamatan.
4. Sesi berkendara secara kronologis tidak dapat
   direkonstruksi.
5. Satuan dan kalibrasi sensor masih perlu diverifikasi.
6. Distribusi kelas yang seimbang belum tentu mencerminkan
   distribusi perilaku pengemudi di dunia nyata.
7. Metode pembentukan dataset perlu diperiksa melalui
   dokumentasi sumber.

## 10. Catatan Dokumentasi

Data dictionary ini digunakan sebagai acuan dalam
memahami struktur dan karakteristik dataset.

Nilai minimum dan maksimum yang teramati digunakan
untuk profiling awal dan tidak secara otomatis menjadi
batas validasi fisik sensor.

Data sumber asli harus dipertahankan tanpa perubahan
selama proses pemrosesan data.
