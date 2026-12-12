# Driver Telemetry Data Pipeline

Proyek ini merupakan implementasi **Data Processing Workflow** untuk mengolah dataset telemetri kendaraan dan menganalisis perilaku pengemudi menggunakan pipeline data terstruktur.

Pipeline mencakup proses ingestion, validation, transformation, loading, exploratory data analysis (EDA), serta pemodelan klasifikasi perilaku pengemudi.

## 1. Tujuan Proyek

Membangun alur pengolahan data yang terstruktur dan terotomatisasi, mulai dari data mentah hingga menghasilkan data warehouse, laporan analisis, dan model klasifikasi perilaku pengemudi.

Kategori perilaku yang dianalisis:
- Safe
- Aggressive
- Distracted

## 2. Dataset

Dataset yang digunakan adalah **Vehicle Telemetry for Driver Behavior Analysis** dari Kaggle.

Sumber: https://www.kaggle.com/datasets/sonalshinde123/vehicle-telemetry-for-driver-behavior-analysis

Informasi dataset:
- Jumlah data: 30.000 baris
- Jumlah kolom sumber: 11
- Jumlah kategori target: 3
- Distribusi kelas: masing-masing 10.000 baris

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

## 5. Struktur Proyek

```text
driver-telemetry-pipeline/
├── dags/             # DAG Apache Airflow
├── data/             # Data pada setiap layer pipeline
├── docs/             # Dokumentasi proyek
├── models/           # Model klasifikasi dan metadata
├── reports/          # Hasil EDA dan evaluasi model
├── src/
│   ├── analytics/    # Exploratory Data Analysis
│   ├── ingestion/    # Proses pengambilan data
│   ├── validation/   # Validasi kualitas data
│   ├── transformation/ # Transformasi data
│   ├── loading/      # Pemuatan ke data warehouse
│   └── modeling/     # Pelatihan dan evaluasi model
├── tests/            # Pengujian pipeline
├── warehouse/        # Database DuckDB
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
- 27 test passed.
- Ruff: All checks passed.

## 10. Dokumentasi

Dokumentasi tambahan tersedia pada direktori `docs/`:

- `architecture.md` — arsitektur dan alur pipeline.
- `dataset_metadata.md` — informasi dan metadata dataset.
- `data_dictionary.md` — penjelasan kolom dan fitur dataset.

## 11. Menjalankan Proyek

Proyek dikembangkan menggunakan WSL2 Ubuntu dan Python virtual environment.

Persiapan lingkungan:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
pip install -r requirements-dev.txt
```

Tempatkan dataset `Driver_Behavior.csv` pada direktori data mentah sesuai konfigurasi proyek.

Untuk menjalankan pengujian:

```bash
ruff check src dags tests
python -m pytest -v
```

Untuk menjalankan pipeline, aktifkan Apache Airflow dan jalankan DAG `driver_telemetry_pipeline` melalui Airflow UI.

## 12. Repositori

GitHub: https://github.com/kadeksavitady/driver-telemetry-pipeline
