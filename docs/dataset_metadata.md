# Metadata Dataset

## 1. Identitas Dataset

| Atribut | Nilai |
|---|---|
| Nama Dataset | Vehicle Telemetry for Driver Behavior Analysis |
| ID Dataset Kaggle | 9256611 (`sonalshinde123/vehicle-telemetry-for-driver-behavior-analysis`) |
| Platform Sumber | Kaggle |
| Pemilik / Penerbit Data | Sonal Shinde (`sonalshinde123`) |
| Tautan Sumber | [Kaggle - Vehicle Telemetry for Driver Behavior Analysis](https://www.kaggle.com/datasets/sonalshinde123/vehicle-telemetry-for-driver-behavior-analysis/data) |
| Nama File Lokal | `Driver_Behavior.csv` |
| Format File | CSV |
| Ukuran File Lokal | 5.414.934 byte (~5,16 MB) |
| Versi / Periode Data | Versi 1 (diperbarui di Kaggle: `2026-01-14T06:35:55.4Z`; dataset sintetis statis tanpa timestamp kejadian) |
| Lisensi / Ketentuan Penggunaan | CC0: Public Domain |
| Tanggal Akses / Unduh | 12 Desember 2026 (timestamp file lokal `2026-12-12 13:57:23 WIB`) |
| Sampel Repository | `data/sample/Driver_Behavior_sample.csv` (300 baris terstratifikasi: 100 per kelas) |

## 2. Karakteristik Dataset

| Atribut | Nilai |
|---|---:|
| Jumlah Baris | 30.000 |
| Jumlah Kolom | 11 |
| Variabel Target | `behavior_label` |
| Jumlah Kelas Target | 3 |
| Distribusi Kelas | Seimbang (masing-masing 10.000 baris) |
| Nilai Kosong (Missing Value) | 0 |
| Duplikasi Baris Penuh | 0 |

Jumlah baris dan kolom tersebut mengacu pada file CSV sumber sebelum proses validasi dan transformasi pipeline. Berdasarkan deskripsi resmi pembuat dataset di Kaggle, data dibangkitkan secara sintetis menggunakan aturan perilaku (*rule-based behavioral logic*), rentang nilai realistis, dan keacakan terkontrol (*controlled randomness*) untuk menyerupai keluaran sensor telemetri kendaraan dan perilaku pengemudi.

## 3. Distribusi Variabel Target

| Kategori Perilaku | Jumlah Data | Persentase |
|---|---:|---:|
| Safe | 10.000 | 33,33% |
| Aggressive | 10.000 | 33,33% |
| Distracted | 10.000 | 33,33% |
| **Total** | **30.000** | **100%** |

Ketiga kelas memiliki jumlah observasi yang sama pada dataset yang dianalisis. Kondisi ini menunjukkan distribusi kelas yang seimbang dalam dataset, tetapi tidak dapat dianggap mewakili proporsi perilaku pengemudi di dunia nyata.

## 4. Unit Observasi

Satu baris dalam dataset merepresentasikan **satu observasi telemetri kendaraan sesaat** (*single vehicle telemetry snapshot*) yang terdiri atas 10 fitur numerik/biner dan 1 label kategori perilaku pengemudi (`behavior_label`).

Berdasarkan pemeriksaan terhadap file CSV, dataset tidak menyediakan atribut berikut:

- Identitas pengemudi (`driver_id`).
- Identitas kendaraan (`vehicle_id`).
- Waktu pengamatan asli (`observation_timestamp`).
- Identitas perjalanan (`trip_id`).

Kolom `ingestion_timestamp` yang ditambahkan pada tahap Bronze Layer adalah waktu pencatatan saat data masuk ke pipeline, bukan waktu perekaman kejadian berkendara. Oleh karena itu, riwayat berkendara individu dan urutan perjalanan secara kronologis tidak dapat direkonstruksi langsung dari dataset ini.

## 5. Tujuan Penggunaan Dataset

Dataset digunakan untuk menjawab pertanyaan analitik utama proyek, yaitu bagaimana karakteristik telemetri kendaraan dapat digunakan untuk membedakan dan mengklasifikasikan perilaku pengemudi ke dalam kategori **Safe**, **Aggressive**, dan **Distracted**.

Kategori target yang digunakan meliputi:

- `Safe`: akselerasi halus, kemudi stabil, tekanan rem rendah, dan waktu reaksi normal.
- `Aggressive`: kecepatan lebih tinggi, akselerasi/pengereman tajam, jarak iring dekat, dan perubahan kemudi mendadak.
- `Distracted`: penyimpangan jalur lebih tinggi, waktu reaksi lambat, kemudi tidak teratur, dan penggunaan ponsel (`phone_usage = 1`).

## 6. Keterbatasan Dataset

1. Data bersifat sintetis (*synthetically generated*), bukan rekaman telemetri kendaraan dunia nyata.
2. Tidak tersedia identitas pengemudi, identitas kendaraan, identitas perjalanan, maupun timestamp pengamatan asli sehingga analisis longitudinal per pengemudi/trip tidak dapat dilakukan.
3. Satuan eksplisit beberapa sensor (`accel_x`, `accel_y`, `brake_pressure`, `steering_angle`, `throttle`, `lane_deviation`, `headway_distance`, `reaction_time`) tidak dirinci secara formal dalam skema Kaggle; tahap transformasi mengasumsikan `accel_x`/`accel_y` dalam `m/s²` dan `headway_distance` dalam `meter`.
4. Distribusi kelas target yang seimbang sempurna (33,33% per kelas) merupakan hasil desain dataset sintetis, bukan proporsi kejadian lalu lintas riil.
5. `phone_usage` (bernilai `1` untuk 100% kelas `Distracted` dan `0` untuk `Safe`/`Aggressive`) serta `reaction_time` memiliki pemisahan sangat kuat terhadap target sehingga dikeluarkan dari fitur model final untuk mengurangi risiko *target leakage*.

## 7. Lisensi dan Distribusi Data

Dataset ini dipublikasikan di Kaggle di bawah lisensi **CC0: Public Domain**. Berdasarkan ketentuan CC0, data dapat disalin, dimodifikasi, dan didistribusikan untuk keperluan pendidikan maupun penelitian tanpa pembatasan hak cipta.

Untuk menjaga ukuran repository Git tetap ringan, file penuh `data/raw/Driver_Behavior.csv` (5,41 MB) tetap dikecualikan melalui `.gitignore` dengan petunjuk pengunduhan di `README.md`, sedangkan **sampel terstratifikasi sebanyak 300 baris** (100 baris per kelas) disediakan langsung pada repository di `data/sample/Driver_Behavior_sample.csv`.

## 8. Integritas Data

File sumber penuh `Driver_Behavior.csv` diidentifikasi menggunakan checksum SHA-256 berikut untuk mendukung *data lineage* dan *idempotent ingestion*:

```text
f9ac7db872d7ecac8fe3bd2d4acf7911e77c129dc917865be95946c3733c72d3
```

## 9. Daftar Verifikasi Metadata

- [x] Memastikan tautan sumber dataset.
- [x] Mencatat pemilik/penerbit data (`Sonal Shinde / sonalshinde123`).
- [x] Memastikan versi dan tanggal pembaruan dataset (`Versi 1`, `2026-01-14`).
- [x] Memverifikasi lisensi dataset (`CC0: Public Domain`).
- [x] Mencatat tanggal akses/unduh (`12 Desember 2026`) dan ukuran file (`5.414.934` byte).
- [x] Mencatat jumlah baris, kolom, unit observasi, keterbatasan, dan checksum SHA-256.
- [x] Menyediakan sampel data yang dapat dibagikan di `data/sample/Driver_Behavior_sample.csv`.
