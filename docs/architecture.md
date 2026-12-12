# Dokumentasi Arsitektur Sistem

## 1. Gambaran Umum Proyek

| Atribut | Keterangan |
|---|---|
| Nama Proyek | Driver Telemetry Pipeline |
| Domain | Transportasi / Telemetri Kendaraan |
| Nama Dataset | Vehicle Telemetry for Driver Behavior Analysis |
| Sumber Dataset | Kaggle |
| File Sumber | Driver_Behavior.csv |
| Jumlah Baris | 30.000 |
| Jumlah Kolom | 11 |
| Variabel Target | behavior_label |
| Jenis Klasifikasi | Klasifikasi Multikelas |

Driver Telemetry Pipeline merupakan proyek pengembangan
alur pemrosesan data secara menyeluruh (end-to-end data
processing workflow) untuk mengolah data telemetri kendaraan
dan melakukan klasifikasi perilaku pengemudi.

Sistem dirancang untuk mengolah data mentah melalui proses
ingestion, validasi, pembersihan, transformasi, dan
penyimpanan ke dalam basis data analitik.

Data yang telah diproses selanjutnya digunakan untuk
analisis eksploratif, visualisasi, serta pengembangan
model klasifikasi perilaku pengemudi.

Kategori perilaku yang menjadi variabel target meliputi:

- Safe: perilaku berkendara aman.
- Aggressive: perilaku berkendara agresif.
- Distracted: perilaku berkendara yang terdistraksi.

## 2. Tujuan Perancangan Sistem

Sistem dirancang untuk mencapai beberapa tujuan berikut:

1. Menerapkan proses ingestion data secara modular
   dan dapat dijalankan ulang tanpa menghasilkan duplikasi.
2. Menambahkan metadata teknis untuk mendukung
   penelusuran asal-usul dan riwayat pemrosesan data.
3. Melakukan validasi terhadap struktur, tipe, dan
   kualitas data.
4. Memisahkan data tidak valid melalui mekanisme karantina.
5. Melakukan pembersihan dan pembentukan fitur turunan.
6. Menyimpan hasil pemrosesan dalam format Parquet.
7. Membangun basis data analitik menggunakan DuckDB.
8. Menerapkan pemodelan data dimensional dengan Star Schema.
9. Mengatur pelaksanaan workflow menggunakan Apache Airflow.
10. Menerapkan pengujian otomatis dan mekanisme pemulihan
    ketika terjadi kegagalan.
11. Menghasilkan analisis dan model klasifikasi perilaku
    pengemudi berdasarkan data telemetri.

## 3. Teknologi yang Digunakan

| Komponen | Teknologi | Fungsi |
|---|---|---|
| Lingkungan Pengembangan | WSL2 Ubuntu 24.04 | Lingkungan pengembangan |
| Bahasa Pemrograman | Python 3.12 | Implementasi pipeline |
| Version Control | Git dan GitHub | Pengelolaan versi kode |
| Pengolahan Data | Pandas | Manipulasi data |
| Penyimpanan Kolumnar | PyArrow dan Parquet | Penyimpanan data |
| Basis Data Analitik | DuckDB | Penyimpanan analitik |
| Orkestrasi Workflow | Apache Airflow | Pengaturan workflow |
| Visualisasi Data | Matplotlib dan Seaborn | Visualisasi analisis |
| Machine Learning | Scikit-learn | Klasifikasi perilaku |
| Pengujian | Pytest | Pengujian otomatis |
| Pemeriksaan Kode | Ruff | Pemeriksaan kualitas kode |
| CI/CD | GitHub Actions | Otomatisasi pengujian |

Seluruh komponen dikembangkan dan dijalankan secara
langsung pada lingkungan WSL2 Ubuntu menggunakan
Python virtual environment tanpa Docker.

Lingkungan Python untuk pemrosesan data dan Apache Airflow
akan dikelola secara terpisah untuk mengurangi potensi
konflik dependency.
