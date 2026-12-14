# Dokumentasi Arsitektur Sistem

## 1. Gambaran Umum Proyek

| Atribut | Keterangan |
|---|---|
| Nama Proyek | Driver Telemetry Pipeline |
| Domain | Transportasi dan telemetri kendaraan |
| Dataset | Vehicle Telemetry for Driver Behavior Analysis |
| File Sumber | `Driver_Behavior.csv` |
| Jumlah Observasi | 30.000 baris |
| Jumlah Kolom Sumber | 11 kolom |
| Variabel Target | `behavior_label` |
| Jenis Analisis | Exploratory Data Analysis dan klasifikasi multikelas |
| Pertanyaan Analitik Utama | Bagaimana karakteristik telemetri kendaraan membedakan perilaku Safe, Aggressive, dan Distracted? |

Driver Telemetry Pipeline merupakan proyek end-to-end data processing workflow untuk mengolah data telemetri kendaraan menjadi data yang siap dianalisis dan digunakan dalam pemodelan klasifikasi perilaku pengemudi.

Sistem mengintegrasikan proses ingestion, validasi, transformasi, penyimpanan data, analisis eksploratif, dan machine learning. Proses utama diatur menggunakan Apache Airflow, sedangkan DuckDB digunakan sebagai basis data analitik.

Kategori perilaku yang dianalisis terdiri atas:

- `Safe`: perilaku berkendara aman.
- `Aggressive`: perilaku berkendara agresif.
- `Distracted`: perilaku berkendara terdistraksi.

## 2. Tujuan Sistem

Sistem dikembangkan untuk:

1. Membangun pipeline pemrosesan data secara modular.
2. Menerapkan ingestion dengan identifikasi sumber dan checksum.
3. Melakukan validasi struktur dan kualitas data.
4. Memisahkan data valid dan tidak valid melalui mekanisme quarantine.
5. Melakukan pembersihan dan feature engineering.
6. Menyimpan hasil pemrosesan dalam format Parquet.
7. Membangun data warehouse menggunakan DuckDB.
8. Menerapkan pemodelan dimensional dengan Star Schema.
9. Mengorkestrasi workflow menggunakan Apache Airflow.
10. Menghasilkan analisis eksploratif dan visualisasi data.
11. Mengembangkan dan mengevaluasi model klasifikasi perilaku pengemudi.
12. Menerapkan pengujian otomatis dan continuous integration.

## 3. Arsitektur dan Alur Pemrosesan

Pipeline utama terdiri atas empat tahapan yang dijalankan secara berurutan.

```mermaid
flowchart TD
    A["Raw Dataset<br/>Driver_Behavior.csv"]
    B["Ingestion<br/>Bronze Layer"]
    C["Validation<br/>Valid Data & Quarantine"]
    D["Transformation<br/>Silver Layer"]
    E["Loading<br/>DuckDB Warehouse"]
    F["Exploratory Data Analysis"]
    G["Machine Learning<br/>Model Training & Evaluation"]
    H["Reports, Visualizations<br/>and Model Artifacts"]

    A --> B --> C --> D --> E
    E --> F --> H
    E --> G --> H
```

### 3.1 Ingestion

Tahap ingestion membaca dataset sumber dan menyimpannya ke Bronze Layer dalam format Parquet.

Proses ini juga mencatat metadata, antara lain:

- Batch ID.
- Waktu ingestion.
- Nama file sumber.
- Checksum SHA-256.
- Nomor baris sumber.

Mekanisme identifikasi batch berdasarkan checksum digunakan untuk mendukung idempotency sehingga pemrosesan ulang file yang sama tidak menghasilkan batch duplikat.

### 3.2 Validation

Tahap validation memeriksa struktur, tipe data, nilai, dan kesesuaian atribut dengan aturan validasi yang ditentukan.

Hasil validasi dipisahkan menjadi:

- **Validated Data:** observasi yang memenuhi aturan validasi.
- **Quarantine Data:** observasi yang tidak memenuhi aturan validasi.

Data yang ditolak dilengkapi informasi alasan penolakan (`rejection_reason`) untuk mendukung penelusuran kualitas data.

### 3.3 Transformation

Tahap transformation melakukan pembersihan data dan pembentukan fitur turunan.

Fitur yang dihasilkan meliputi:

| Fitur | Definisi |
|---|---|
| `speed_mps` | Konversi kecepatan dari km/jam menjadi m/s |
| `time_headway_sec` | Estimasi waktu headway berdasarkan jarak dan kecepatan |
| `total_g_force` | Magnitudo percepatan yang dinyatakan dalam satuan g |
| `speed_category` | Kategori kecepatan Rendah, Sedang, dan Tinggi |

Hasil transformasi disimpan dalam Silver Layer menggunakan format Parquet.

Perhitungan `time_headway_sec` dan `total_g_force` menggunakan asumsi satuan pengukuran yang masih perlu diverifikasi berdasarkan dokumentasi dataset asli.

Kategori kecepatan ditetapkan untuk kebutuhan analisis:

- Rendah: kecepatan ≤ 50 km/jam.
- Sedang: kecepatan > 50 hingga ≤ 70 km/jam.
- Tinggi: kecepatan > 70 km/jam.

Kategori tersebut merupakan pengelompokan analitis dalam proyek, bukan standar batas keselamatan berkendara.

### 3.4 Loading

Tahap loading memasukkan data hasil transformasi ke dalam DuckDB Warehouse.

Penyimpanan menggunakan pendekatan Star Schema yang terdiri atas tabel fakta dan tabel dimensi.

## 4. Arsitektur Data Warehouse

Data warehouse menggunakan satu tabel fakta dan tiga tabel dimensi.

| Tabel | Jenis | Fungsi |
|---|---|---|
| `fact_driving_observation` | Fact | Menyimpan observasi telemetri kendaraan |
| `dim_behavior` | Dimension | Menyimpan kategori perilaku pengemudi |
| `dim_speed_category` | Dimension | Menyimpan kategori kecepatan |
| `dim_source_batch` | Dimension | Menyimpan informasi batch sumber data |

Tabel fakta menghubungkan observasi dengan tabel dimensi melalui foreign key.

Pendekatan ini mempermudah proses agregasi dan analisis berdasarkan kategori perilaku, kategori kecepatan, dan batch sumber.

## 5. Analisis dan Pemodelan

Data yang telah dimuat ke DuckDB digunakan untuk dua kegiatan lanjutan.

### 5.1 Exploratory Data Analysis

Analisis eksploratif dilakukan untuk memahami karakteristik data dan hubungan antaratribut.

Analisis mencakup:

- Distribusi kategori perilaku pengemudi.
- Statistik deskriptif fitur numerik.
- Distribusi kategori kecepatan berdasarkan perilaku.
- Hubungan penggunaan ponsel dengan kategori perilaku.

Hasil analisis disimpan dalam bentuk CSV dan visualisasi PNG pada direktori `reports/`.

### 5.2 Machine Learning

Pemodelan dilakukan untuk mengklasifikasikan perilaku pengemudi berdasarkan atribut telemetri kendaraan.

Tahapan pemodelan meliputi:

1. Persiapan fitur dan variabel target.
2. Perbandingan beberapa algoritma klasifikasi.
3. Evaluasi menggunakan Stratified 5-Fold Cross-Validation.
4. Analisis feature importance.
5. Pelatihan model final.
6. Penyimpanan model dan metadata.

Model final yang digunakan adalah Random Forest Classifier dengan 300 estimator dan delapan fitur masukan.

Fitur `reaction_time` dan `phone_usage` tidak digunakan pada model final karena ditemukan hubungan yang sangat kuat dengan label target pada analisis awal. Keputusan ini dilakukan untuk mengurangi risiko model memanfaatkan pola yang berpotensi menyebabkan data leakage.

## 6. Orkestrasi Workflow

Apache Airflow digunakan untuk mengatur urutan eksekusi pipeline.

| Konfigurasi | Nilai |
|---|---|
| DAG ID | `driver_telemetry_pipeline` |
| Task | ingestion, validation, transformation, loading |
| Jadwal | Setiap hari pukul 02.00 |
| Timezone | Asia/Jakarta |
| Retry | 1 kali |
| Retry Delay | 5 menit |
| Max Active Runs | 1 |

Setiap task meneruskan informasi lokasi output kepada task berikutnya melalui XCom.

Sistem juga menggunakan callback untuk mencatat informasi kegagalan task sebagai bagian dari mekanisme monitoring dan pemulihan workflow.

## 7. Pengujian dan Continuous Integration

Pengujian dilakukan menggunakan Pytest untuk memeriksa fungsi pipeline, analisis, pemodelan, dan konfigurasi DAG.

Pemeriksaan kualitas kode dilakukan menggunakan Ruff.

GitHub Actions digunakan untuk menjalankan pemeriksaan secara otomatis ketika terdapat push atau pull request ke repository.

Workflow CI mencakup:

- Instalasi dependency.
- Pemeriksaan kompatibilitas dependency.
- Pemeriksaan kualitas kode menggunakan Ruff.
- Eksekusi pengujian otomatis menggunakan Pytest.

## 8. Teknologi yang Digunakan

| Komponen | Teknologi |
|---|---|
| Lingkungan Pengembangan | WSL2 Ubuntu 24.04 |
| Bahasa Pemrograman | Python 3.12 |
| Version Control | Git dan GitHub |
| Data Processing | Pandas dan NumPy |
| Penyimpanan Kolumnar | PyArrow dan Parquet |
| Data Warehouse | DuckDB |
| Workflow Orchestration | Apache Airflow 3.4.1 |
| Exploratory Data Analysis | Pandas, Matplotlib, Seaborn |
| Machine Learning | Scikit-learn |
| Model Serialization | Joblib |
| Unit Testing | Pytest |
| Code Quality | Ruff |
| Continuous Integration | GitHub Actions |
| Container & Deployment | Docker dan Docker Compose |

Pengembangan dijalankan pada WSL2 Ubuntu menggunakan Python 3.12 virtual environment serta dikemas untuk deployment yang dapat direproduksi menggunakan `Dockerfile` dan `docker-compose.yml` (Apache Airflow 3.4.1 + volume persisten DuckDB).

## 9. Struktur Direktori Proyek

```text
driver-telemetry-pipeline/
├── .github/
│   └── workflows/
│       └── ci.yml
├── dags/
│   └── driver_telemetry_dag.py
├── data/
│   ├── raw/
│   ├── bronze/
│   ├── validated/
│   ├── silver/
│   └── quarantine/
├── docs/
│   ├── architecture.md
│   ├── data_dictionary.md
│   ├── dataset_metadata.md
│   └── final_report.md
├── models/
│   ├── driver_behavior_classifier.joblib
│   └── model_metadata.json
├── reports/
│   ├── figures/
│   └── *.csv
├── src/
│   ├── analytics/
│   ├── ingestion/
│   ├── loading/
│   ├── modeling/
│   ├── transformation/
│   └── validation/
├── tests/
│   ├── dags/
│   └── unit/
├── warehouse/
├── requirements.txt
└── requirements-dev.txt
```

File data mentah, hasil pemrosesan lokal, database DuckDB, dan log operasional tidak seluruhnya disertakan dalam repository. Direktori dan file yang dikecualikan mengikuti konfigurasi `.gitignore`.
