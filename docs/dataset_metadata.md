# Metadata Dataset

## 1. Identitas Dataset

| Atribut | Nilai |
|---|---|
| Nama Dataset | Vehicle Telemetry for Driver Behavior Analysis |
| Platform Sumber | Kaggle |
| Nama Pengunggah | Sonal Shinde (perlu dicocokkan kembali dengan halaman Kaggle) |
| Tautan Sumber | [Kaggle - Vehicle Telemetry for Driver Behavior Analysis](https://www.kaggle.com/datasets/sonalshinde123/vehicle-telemetry-for-driver-behavior-analysis/data) |
| Nama File Lokal | Driver_Behavior.csv |
| Format File | CSV |
| Versi Dataset | Belum diverifikasi |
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

## 3. Distribusi Variabel Target

| Kategori Perilaku | Jumlah Data | Persentase |
|---|---:|---:|
| Safe | 10.000 | 33,33% |
| Aggressive | 10.000 | 33,33% |
| Distracted | 10.000 | 33,33% |
| Total | 30.000 | 100% |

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
perilaku pengemudi.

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
6. Distribusi kelas target dalam dataset seimbang,
   sehingga belum tentu mencerminkan distribusi perilaku
   berkendara di dunia nyata.
7. Metode pembentukan atau pengumpulan data perlu
   diperiksa melalui deskripsi resmi dataset di Kaggle.
8. Rentang nilai yang ditemukan pada dataset tidak boleh
   langsung dianggap sebagai batas fisik sensor yang resmi.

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

Informasi ukuran file dan checksum dicatat berdasarkan
hasil pemeriksaan file lokal.

## 9. Daftar Verifikasi Metadata

- [ ] Memverifikasi nama pemilik atau pengunggah dataset.
- [ ] Memastikan tautan resmi dataset.
- [ ] Mencatat versi dataset.
- [ ] Memverifikasi lisensi dataset.
- [ ] Mencatat tanggal pengunduhan asli.
- [ ] Memverifikasi satuan pengukuran sensor.
- [ ] Mencatat ukuran file lokal.
- [ ] Mencatat checksum SHA-256.
