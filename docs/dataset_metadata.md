# Metadata Dataset

## 1. Identitas Dataset

| Atribut | Nilai |
|---|---|
| Nama Dataset | Vehicle Telemetry for Driver Behavior Analysis |
| Platform Sumber | Kaggle |
| Nama Pengunggah | Sonal Shinde |
| Tautan Sumber | [Kaggle - Vehicle Telemetry for Driver Behavior Analysis](https://www.kaggle.com/datasets/sonalshinde123/vehicle-telemetry-for-driver-behavior-analysis/data) |
| Nama File Lokal | Driver_Behavior.csv |
| Format File | CSV |
| Versi Dataset | Belum dicatat |
| Lisensi Dataset | Belum diverifikasi |
| Tanggal Pengunduhan | Belum dicatat |
| Tanggal Pemeriksaan Lokal | 12 Desember 2026 |

## 2. Karakteristik Dataset

| Atribut | Nilai |
|---|---:|
| Jumlah Baris | 30.000 |
| Jumlah Kolom | 11 |
| Variabel Target | behavior_label |
| Jumlah Kelas Target | 3 |
| Distribusi Kelas | Seimbang |

Jumlah baris dan kolom tersebut mengacu pada file CSV sumber
sebelum proses validasi dan transformasi pipeline.

## 3. Distribusi Variabel Target

| Kategori Perilaku | Jumlah Data | Persentase |
|---|---:|---:|
| Safe | 10.000 | 33,33% |
| Aggressive | 10.000 | 33,33% |
| Distracted | 10.000 | 33,33% |
| **Total** | **30.000** | **100%** |

Ketiga kelas memiliki jumlah observasi yang sama pada dataset
yang dianalisis. Kondisi ini menunjukkan distribusi kelas
yang seimbang dalam dataset, tetapi tidak dapat dianggap
mewakili proporsi perilaku pengemudi di dunia nyata.

## 4. Unit Observasi

Satu baris dalam dataset merepresentasikan satu observasi
telemetri kendaraan sebagaimana disediakan oleh sumber data.

Berdasarkan pemeriksaan terhadap file CSV, dataset tidak
menyediakan atribut berikut:

- Identitas pengemudi (driver identifier).
- Identitas kendaraan (vehicle identifier).
- Waktu pengamatan (observation timestamp).
- Identitas perjalanan (trip identifier).

Oleh karena itu, riwayat berkendara individu dan urutan
perjalanan secara kronologis tidak dapat direkonstruksi
secara langsung dari dataset ini.

## 5. Tujuan Penggunaan Dataset

Dataset digunakan untuk analisis dan klasifikasi multikelas
perilaku pengemudi berdasarkan atribut telemetri kendaraan.

Kategori target yang digunakan meliputi:

- Safe: perilaku berkendara aman.
- Aggressive: perilaku berkendara agresif.
- Distracted: perilaku berkendara yang terdistraksi.

Analisis dilakukan untuk mempelajari hubungan antara
atribut telemetri kendaraan dengan kategori perilaku
yang telah disediakan dalam dataset.

## 6. Keterbatasan Dataset

1. Tidak tersedia identitas pengemudi.
2. Tidak tersedia identitas kendaraan.
3. Tidak tersedia timestamp pengamatan.
4. Urutan perjalanan atau sesi berkendara tidak dapat
   direkonstruksi secara kronologis.
5. Satuan dan kalibrasi beberapa sensor masih perlu
   diverifikasi berdasarkan dokumentasi sumber.
6. Distribusi kelas target yang seimbang belum tentu
   mencerminkan distribusi perilaku berkendara di dunia nyata.
7. Metode pembentukan dan pengumpulan data perlu
   diperiksa melalui deskripsi resmi dataset.
8. Rentang nilai yang ditemukan pada dataset tidak boleh
   langsung dianggap sebagai batas fisik sensor yang resmi.
9. Hubungan yang sangat kuat antara beberapa atribut
   dengan label target perlu diperhatikan dalam pemodelan
   karena berpotensi menyebabkan target leakage.

## 7. Lisensi dan Distribusi Data

Lisensi dataset harus diverifikasi melalui halaman resmi
Kaggle sebelum dataset digunakan untuk distribusi ulang.

File dataset mentah tidak dimasukkan ke dalam repository
Git secara otomatis.

Distribusi ulang file CSV hanya dapat dilakukan setelah
ketentuan lisensi dan hak penggunaan dataset dipastikan.

## 8. Integritas Data

File sumber diidentifikasi menggunakan checksum SHA-256.

Checksum digunakan untuk memastikan identitas file sumber
serta mendeteksi perubahan pada dataset.

File sumber asli harus dipertahankan tanpa perubahan
selama proses pengolahan data.

**SHA-256:**

```text
f9ac7db872d7ecac8fe3bd2d4acf7911e77c129dc917865be95946c3733c72d3
```

## 9. Daftar Verifikasi Metadata

- [x] Memastikan tautan sumber dataset.
- [x] Mencatat nama pengunggah sesuai tampilan Kaggle.
- [x] Mencatat jumlah baris dan kolom file lokal.
- [x] Mencatat distribusi kelas target.
- [x] Mencatat checksum SHA-256.
- [ ] Memastikan versi dataset.
- [ ] Memverifikasi lisensi dataset.
- [ ] Mencatat tanggal pengunduhan asli.
- [ ] Memverifikasi satuan pengukuran sensor.
- [ ] Mencatat ukuran file lokal.
- [ ] Memeriksa dokumentasi metode pengumpulan data.
