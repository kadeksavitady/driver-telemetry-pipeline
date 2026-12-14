# Driver Telemetry Data Pipeline

Proyek ini merupakan implementasi **Data Processing Workflow** untuk mengolah dataset telemetri kendaraan dan menganalisis perilaku pengemudi menggunakan pipeline data terstruktur.

Pipeline mencakup proses ingestion, validation, transformation, loading, exploratory data analysis (EDA), serta pemodelan klasifikasi perilaku pengemudi.

## 1. Tujuan Proyek dan Pertanyaan Analitik

Membangun alur pengolahan data yang terstruktur dan terotomatisasi, mulai dari data mentah hingga menghasilkan data warehouse, laporan analisis, dan model klasifikasi perilaku pengemudi.

**Pertanyaan Analitik Utama:**
> Bagaimana karakteristik telemetri kendaraan dapat digunakan untuk membedakan dan mengklasifikasikan perilaku pengemudi ke dalam kategori `Safe`, `Aggressive`, dan `Distracted`?

Sub-pertanyaan yang dijawab oleh pipeline dan analisis:
1. Bagaimana perbedaan profil kecepatan, percepatan (`total_g_force`), tekanan rem, penyimpangan jalur, dan jarak iring antar kategori perilaku?
2. Bagaimana dampak pengucualian fitur berpotensi *target leakage* (`reaction_time` dan `phone_usage`) terhadap performa model klasifikasi?

Kategori perilaku yang dianalisis:
- Safe
- Aggressive
- Distracted

## 2. Dataset

Dataset yang digunakan adalah **Vehicle Telemetry for Driver Behavior Analysis** dari Kaggle.

- **Tautan sumber:** https://www.kaggle.com/datasets/sonalshinde123/vehicle-telemetry-for-driver-behavior-analysis/data
- **Pemilik / Penerbit:** Sonal Shinde (`sonalshinde123`)
- **Lisensi:** CC0: Public Domain
- **Versi / Pembaruan:** Versi 1 (`lastUpdated`: `2026-01-14T06:35:55.4Z`, dataset sintetis statis)
- **Tanggal Akses / Unduh:** 12 Desember 2026 (`Driver_Behavior.csv`, `5.414.934` byte)
- **Unit Observasi:** Satu baris merepresentasikan satu observasi telemetri kendaraan sesaat tanpa ID pengemudi/kendaraan/trip dan tanpa timestamp kejadian asli.
- **Jumlah data:** 30.000 baris, 11 kolom sumber, 3 kelas target seimbang (masing-masing 10.000 baris).
- **Sampel data di repository:** `data/sample/Driver_Behavior_sample.csv` (300 baris terstratifikasi, 100 baris per kelas, dapat dibagikan sesuai lisensi CC0).

Dataset memuat informasi kecepatan, akselerasi, tekanan rem, sudut kemudi, penggunaan throttle, penyimpangan jalur, penggunaan ponsel, jarak kendaraan di depan, waktu reaksi, dan label perilaku.

## 3. Arsitektur Pipeline

Pipeline terdiri dari empat tahapan utama:

1. **Ingestion** — mengambil data sumber, menghitung checksum, dan menyimpan data ke Bronze Layer.
2. **Validation** — memeriksa skema, metadata, duplikasi, tipe data, dan kualitas nilai. Data yang tidak memenuhi aturan dipisahkan ke Quarantine Layer.
3. **Transformation** — membersihkan data dan membentuk fitur turunan untuk kebutuhan analisis.
4. **Loading** — memuat data hasil transformasi ke DuckDB Data Warehouse.

Orkestrasi dilakukan menggunakan Apache Airflow melalui DAG `driver_telemetry_pipeline`.

Alur pipeline:

`Ingestion → Validation → Transformation → Loading`

**Idempotency & Dampak Cleaning:**
- Setiap tahap dilengkapi pemeriksaan integritas berbasis SHA-256 sehingga eksekusi ulang pada input yang sama berstatus `skipped`, sedangkan tahap Loading melakukan penghapusan dan pemuatan ulang per `batch_id` dalam transaksi DuckDB agar jumlah baris `fact_driving_observation` tetap `30.000` tanpa duplikasi.
- Pemeriksaan data sumber menunjukkan `0` missing value, `0` duplikasi penuh, dan `0` baris quarantine (`30.000` baris lolos ke Silver). Outlier numerik yang finite dan memenuhi kontrak domain tetap dipertahankan (tidak dihapus/di-clip) agar distribusi alami profil perilaku tetap terjaga untuk EDA dan Random Forest.

## 4. Teknologi

| Teknologi | Kegunaan |
|---|---|
| Python | Bahasa pemrograman utama |
| Pandas & NumPy | Pengolahan dan analisis data |
| Apache Airflow | Orkestrasi pipeline |
| DuckDB | Data warehouse |
| Parquet | Penyimpanan data |
| Scikit-learn | Pemodelan dan evaluasi |
| Pytest | Pengujian |
| Ruff | Pemeriksaan kualitas kode |
| GitHub Actions | Continuous Integration |
| Docker | Menyediakan lingkungan eksekusi berbasis container |
| Docker Compose | Mengelola konfigurasi dan deployment layanan |

## 5. Struktur Proyek

```text
driver-telemetry-pipeline/
├── .dockerignore           # File yang dikecualikan dari build context
├── dags/                   # DAG Apache Airflow
├── data/                   # Data pada setiap layer pipeline
├── docs/                   # Dokumentasi proyek
├── Dockerfile              # Konfigurasi Docker image
├── docker-compose.yml      # Konfigurasi deployment
├── models/                 # Model klasifikasi dan metadata
├── reports/                # Hasil EDA dan evaluasi model
├── requirements-docker.txt # Dependensi khusus Docker
├── src/
│   ├── analytics/          # Exploratory Data Analysis
│   ├── ingestion/          # Proses pengambilan data
│   ├── validation/         # Validasi kualitas data
│   ├── transformation/     # Transformasi data
│   ├── loading/            # Pemuatan ke data warehouse
│   └── modeling/           # Pelatihan dan evaluasi model
├── tests/                  # Pengujian pipeline
├── warehouse/              # Database DuckDB
├── requirements.txt
└── requirements-dev.txt
```
## 6. Data Warehouse

Data hasil pemrosesan disimpan menggunakan DuckDB dengan pendekatan **Star Schema**.

Tabel yang digunakan:
- `fact_driving_observation`
- `dim_behavior`
- `dim_source_batch`
- `dim_speed_category`

Data warehouse menyimpan 30.000 observasi hasil pemrosesan dataset.

## 7. Exploratory Data Analysis (EDA)

EDA dilakukan untuk memahami distribusi kategori perilaku dan karakteristik fitur telemetri.

Hasil analisis disimpan dalam format CSV dan visualisasi PNG pada direktori `reports/`.

Beberapa aspek yang dianalisis:
- Distribusi kategori perilaku pengemudi.
- Perbandingan karakteristik fitur berdasarkan perilaku.
- Hubungan penggunaan ponsel dengan kategori perilaku.
- Distribusi kategori kecepatan berdasarkan perilaku.

## 8. Modeling

Pemodelan dilakukan untuk mengklasifikasikan perilaku pengemudi menggunakan tiga algoritma:
- Logistic Regression
- Decision Tree
- Random Forest

Random Forest dipilih sebagai model final dengan menggunakan 8 fitur:
- `speed_kmph`
- `accel_x`
- `accel_y`
- `brake_pressure`
- `steering_angle`
- `throttle`
- `lane_deviation`
- `headway_distance`

Fitur `reaction_time` dan `phone_usage` tidak digunakan pada model final karena memiliki hubungan yang sangat kuat dengan target sehingga berpotensi menyebabkan target leakage.

### Hasil Evaluasi Model Final

Evaluasi menggunakan Stratified 5-Fold Cross-Validation dengan prediksi out-of-fold.

| Metrik | Hasil |
|---|---:|
| Accuracy | 0.9988 |
| Balanced Accuracy | 0.9988 |
| Precision Macro | 0.9988 |
| Recall Macro | 0.9988 |
| F1-Score Macro | 0.9988 |

Model final dan metadata tersimpan pada direktori `models/`. Hasil evaluasi dan visualisasi tersedia pada direktori `reports/`.

**Catatan:** Hasil evaluasi berasal dari dataset yang digunakan dalam pengembangan. Pengujian pada dataset eksternal belum dilakukan sehingga performa tersebut belum dapat dianggap mewakili kondisi operasional nyata.

## 9. Pengujian dan CI/CD

Pengujian dilakukan menggunakan Pytest untuk memeriksa fungsi pengolahan data, analisis, pemodelan, dan DAG.

Pemeriksaan kualitas kode menggunakan Ruff, sedangkan GitHub Actions menjalankan proses pemeriksaan secara otomatis ketika perubahan dikirim ke repositori.

Hasil pengujian terakhir:
- 31 test passed (termasuk 4 uji idempotency pipeline).
- Ruff: All checks passed.

## 10. Dokumentasi

Dokumentasi tambahan tersedia pada direktori `docs/`:

- `architecture.md` — arsitektur dan alur pipeline.
- `dataset_metadata.md` — informasi dan metadata dataset.
- `data_dictionary.md` — penjelasan kolom dan fitur dataset.
- `final_report.md` — laporan akhir ringkas dan checklist luaran proyek.

## 11. Menjalankan Proyek

Proyek dikembangkan menggunakan WSL2 Ubuntu, Python 3.12, dan Apache Airflow 3.4.1. Proyek dapat dijalankan secara lokal maupun menggunakan Docker Compose.

### A. Menjalankan Secara Lokal

#### 1. Persiapan Lingkungan

Buat dan aktifkan Python virtual environment:

```bash
python3.12 -m venv .venv
source .venv/bin/activate
```

Instal Apache Airflow dan dependensi proyek menggunakan constraint resmi:

```bash
AIRFLOW_VERSION=3.4.1
PYTHON_VERSION=3.12

CONSTRAINT_URL="https://raw.githubusercontent.com/apache/airflow/constraints-${AIRFLOW_VERSION}/constraints-${PYTHON_VERSION}.txt"

pip install "apache-airflow==${AIRFLOW_VERSION}" \
"apache-airflow-providers-standard==1.22.1" \
-r requirements-dev.txt \
--constraint "${CONSTRAINT_URL}"
```

#### 2. Persiapan Dataset

Tempatkan dataset `Driver_Behavior.csv` pada direktori data mentah:

```text
data/raw/Driver_Behavior.csv
```

#### 3. Menjalankan Pipeline

Jalankan Apache Airflow menggunakan perintah:

```bash
airflow standalone
```

Buka Airflow Web UI melalui browser:

`http://localhost:8080`

Selanjutnya, buka DAG `driver_telemetry_pipeline` dan jalankan pipeline melalui Airflow UI.

### B. Menjalankan Pengujian

Pengujian dilakukan untuk memeriksa fungsi pipeline dan kualitas kode.

#### 1. Pemeriksaan Kualitas Kode

Jalankan Ruff untuk memeriksa kualitas kode:

```bash
ruff check src dags tests
```

#### 2. Unit Test dan Data Quality Test

Jalankan pengujian menggunakan Pytest:

```bash
python -m pytest -v
```

Hasil pengujian terakhir menunjukkan 31 test berhasil dijalankan (termasuk pengujian idempotency end-to-end).

### C. Menjalankan dengan Docker Compose

Docker Compose digunakan untuk menyediakan lingkungan eksekusi yang konsisten dan dapat direproduksi. Deployment menggunakan Docker image berbasis Apache Airflow 3.4.1 dan Python 3.12.

#### 1. Prasyarat

Pastikan perangkat telah memiliki:
- Docker Engine atau Docker Desktop.
- Docker Compose.
- Dataset `Driver_Behavior.csv` pada direktori `data/raw/`.

#### 2. Membangun Docker Image

Jalankan perintah berikut dari direktori utama proyek:

```bash
docker compose build
```

Perintah ini membangun Docker image berdasarkan konfigurasi `Dockerfile` dan memasang dependensi yang ditentukan dalam `requirements-docker.txt`.

#### 3. Inisialisasi Database Airflow

Pada deployment pertama, buat direktori penyimpanan Airflow dan inisialisasi database metadata:

```bash
mkdir -p .airflow-docker
docker compose run --rm --no-deps airflow airflow db migrate
```

Langkah migrasi ini hanya diperlukan pada inisialisasi pertama atau ketika terdapat perubahan skema database Airflow yang memerlukan migrasi.

#### 4. Menjalankan Deployment

Jalankan layanan Airflow menggunakan Docker Compose:

```bash
docker compose up -d
```

Periksa status container:

```bash
docker compose ps
```

Pastikan container Airflow berada dalam kondisi berjalan.

#### 5. Mengakses Airflow Web UI

Buka alamat berikut melalui browser:

`http://localhost:8080`

Deployment dikonfigurasi menggunakan dua akun:
- `airflow`
- `kadek`

Pada deployment baru, password kedua akun dibuat secara otomatis oleh SimpleAuthManager dan disimpan dalam file:

```text
.airflow-docker/simple_auth_manager_passwords.json.generated
```

Password dapat diperoleh melalui log startup Airflow ketika akun pertama kali dibuat:

```bash
docker compose logs airflow

```

Jangan membagikan atau mengunggah file kredensial ke repositori.

#### 6. Menjalankan Pipeline

Setelah berhasil masuk ke Airflow Web UI:

1. Buka halaman DAGs.
2. Cari DAG `driver_telemetry_pipeline`.
3. Aktifkan DAG apabila masih dalam kondisi paused.
4. Jalankan DAG melalui fitur Trigger.
5. Pantau status setiap task melalui Grid View.

Urutan proses pipeline:

`Ingestion → Validation → Transformation → Loading`

#### 7. Memantau dan Menghentikan Deployment

Untuk memeriksa status container:

```bash
docker compose ps
```

Untuk melihat log Airflow:

```bash
docker compose logs -f airflow
```

Untuk menghentikan container:

```bash
docker compose stop
```

Untuk menjalankan kembali layanan:

```bash
docker compose up -d
```

Untuk melakukan restart container:

```bash
docker compose restart airflow
```

Data pipeline, database DuckDB, model, dan metadata Airflow disimpan melalui direktori yang di-mount ke container sehingga tetap tersedia setelah container dihentikan atau direstart.

**Catatan:** Deployment menggunakan Airflow Standalone, SQLite, dan SimpleAuthManager yang ditujukan untuk pengembangan, pengujian, dan demonstrasi lokal, bukan lingkungan produksi.

## 12. Repositori

GitHub: https://github.com/kadeksavitady/driver-telemetry-pipeline
