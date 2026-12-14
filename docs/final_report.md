# Laporan Akhir Proyek — Driver Telemetry Data Pipeline

**Mata Kuliah:** Praktikum Data Processing Workflow  
**Mahasiswa:** Kadek Savita Dyutianaya (NRP 3324600033 — D4 Sains Data Terapan B)  
**Dosen Pengampu:** Pak Isbat Uzzin Nadhori S.Kom., M.T  
**Repository GitHub:** https://github.com/kadeksavitady/driver-telemetry-pipeline  
**Video Demo End-to-End:** https://youtu.be/xtMkjQ6fTm8  

---

## 1. Pertanyaan Analitik Utama

> **Bagaimana karakteristik telemetri kendaraan dapat digunakan untuk membedakan dan mengklasifikasikan perilaku pengemudi ke dalam kategori `Safe`, `Aggressive`, dan `Distracted`?**

Sub-pertanyaan analitik:
1. Bagaimana perbedaan distribusi fitur kecepatan, akselerasi (`total_g_force`), tekanan rem, penyimpangan jalur, dan jarak iring pada tiap kategori perilaku?
2. Bagaimana performa model klasifikasi perilaku pengemudi setelah fitur berpotensi *target leakage* (`reaction_time` dan `phone_usage`) dikecualikan?

---

## 2. Metadata dan Sampel Dataset

- **Nama Dataset:** Vehicle Telemetry for Driver Behavior Analysis (Kaggle ID `9256611`)
- **Tautan Sumber:** https://www.kaggle.com/datasets/sonalshinde123/vehicle-telemetry-for-driver-behavior-analysis/data
- **Pemilik / Penerbit Data:** Sonal Shinde (`sonalshinde123`)
- **Lisensi:** `CC0: Public Domain`
- **Versi / Periode Data:** Versi 1 (`lastUpdated`: `2026-01-14T06:35:55.4Z`; dataset sintetis statis)
- **Tanggal Akses / Unduh:** 12 Desember 2026 (`Driver_Behavior.csv`, `5.414.934` byte)
- **SHA-256 Sumber:** `f9ac7db872d7ecac8fe3bd2d4acf7911e77c129dc917865be95946c3733c72d3`
- **Unit Observasi:** Satu baris mewakili satu observasi telemetri sesaat (10 fitur masukan + 1 label `behavior_label`), tanpa ID pengemudi/kendaraan/trip dan tanpa timestamp kejadian asli.
- **Sampel Repository:** `data/sample/Driver_Behavior_sample.csv` berisi 300 baris terstratifikasi (100 `Safe`, 100 `Aggressive`, 100 `Distracted`) yang dibagikan sesuai lisensi `CC0: Public Domain`.

---

## 3. Arsitektur, Dampak Cleaning, dan Idempotency Pipeline

### 3.1 Alur Pipeline & Dampak Keputusan Cleaning

Pipeline dibangun melalui empat layer (`Bronze -> Validated / Quarantine -> Silver -> DuckDB Star Schema`):
- **Pemeriksaan Missing Value & Duplikasi:** Dataset sumber (`30.000` baris, `11` kolom) memiliki `0` missing value dan `0` duplikasi penuh.
- **Penanganan Data Tidak Valid:** Seluruh `30.000` baris memenuhi kontrak skema, tipe numerik finite, domain non-negatif/positif, nilai biner `phone_usage`, dan label `Safe`/`Aggressive`/`Distracted`, sehingga `30.000` baris lolos ke `Validated`/`Silver` dan `0` baris masuk ke `Quarantine`.
- **Perlakuan terhadap Outlier:** Fungsi `clean_dataframe()` secara eksplisit mempertahankan seluruh nilai ekstrem yang masih finite dan valid menurut aturan domain (tidak melakukan penghapusan atau clipping), karena batas kalibrasi fisik sensor resmi tidak tersedia dari sumber Kaggle.
- **Dampak terhadap Distribusi & Analisis:** Proporsi seimbang `10.000` observasi per kelas (`33,33%`) tetap utuh 100% tanpa bias seleksi. Nilai ekstrem alami (seperti kecepatan tinggi pada `Aggressive` atau `lane_deviation` tinggi pada `Distracted`) tetap terwakili dalam boxplot EDA maupun pemisahan pohon keputusan Random Forest, sementara standarisasi `strip()` pada label dan casting `int64` pada `phone_usage` menjamin konsistensi *foreign key* pada Star Schema DuckDB.

### 3.2 Verifikasi Idempotency Pipeline

Idempotency dibuktikan melalui dua cara:
1. **Pengujian Otomatis (`tests/unit/test_idempotency.py`):** 4 unit test khusus membuktikan eksekusi berulang (`Run 1 -> Run 2`) pada `run_ingestion`, `run_validation`, `run_transformation`, dan `load_to_warehouse` menghasilkan status `created` lalu `skipped` untuk tahap Parquet serta jumlah baris konstan di DuckDB.
2. **Pengujian Data Aktual (2x berturut-turut pada `Driver_Behavior.csv` dan `warehouse/driver_telemetry.duckdb`):**
   - `Run 1`: `ingest=skipped | valid=skipped | transform=skipped | load_rows=30000 | duck_fact=30000 | duck_distinct=30000 | duck_batches=1`
   - `Run 2`: `ingest=skipped | valid=skipped | transform=skipped | load_rows=30000 | duck_fact=30000 | duck_distinct=30000 | duck_batches=1`

---

## 4. Orkestrasi Airflow, Monitoring, dan Failure Recovery

- **DAG ID:** `driver_telemetry_pipeline` (`ingestion >> validation >> transformation >> loading`), jadwal `0 2 * * *` (`Asia/Jakarta`), `retries=1`, `retry_delay=5 menit`, `on_retry_callback` dan `on_failure_callback`.
- **Bukti Kegagalan & Pemulihan Aktual:** Pada run `manual__2026-12-12T13:58:07.488859+00:00`, `attempt=1.log` mencatat kegagalan ter-simulasi pada task `ingestion` (`SIMULASI FAILURE: ingestion gagal pada percobaan pertama.`) beserta pemicuan callback `AIRFLOW TASK FAILURE`, kemudian pada percobaan ulang (`attempt=2.log`), task `ingestion` pulih (`AIRFLOW: INGESTION SELESAI | STATUS: skipped`) sehingga task hilir dapat melanjutkan hingga selesai.

---

## 5. Hasil EDA, Pemodelan, Pengujian, dan Deployment

- **EDA:** `Aggressive` memiliki rata-rata kecepatan (`75,04 km/jam`), `total_g_force` (`0,2649`), dan `brake_pressure` (`69,91`) tertinggi; `Distracted` memiliki `lane_deviation` (`1,0026`) dan `reaction_time` (`1,5988`) tertinggi serta 100% `phone_usage = 1`; `Safe` memiliki `headway_distance` (`37,54`) terbesar dan tekanan rem terendah (`12,46`).
- **Modeling:** Fitur `reaction_time` dan `phone_usage` dikeluarkan dari model final untuk menghindari risiko *target leakage*. Random Forest (300 estimator, 8 fitur) dipilih dengan skor Stratified 5-Fold CV (`Accuracy`, `Balanced Accuracy`, `Precision Macro`, `Recall Macro`, `F1-Score Macro`) sebesar `0,9988`.
- **Quality & Testing:** `ruff check src dags tests` lulus (`All checks passed!`) dan `python -m pytest -v` meluluskan seluruh **31 pengujian** (`31 passed`).
- **CI/CD & Reproducible Deployment:** GitHub Actions (`.github/workflows/ci.yml`) menjalankan Ruff dan Pytest otomatis, sedangkan deployment container yang dapat direproduksi menggunakan `Dockerfile` dan `docker-compose.yml` (Airflow 3.4.1 + volume persisten DuckDB) telah diuji dan mempertahankan 2 riwayat run DAG serta 30.000 baris data warehouse setelah container direstart.
