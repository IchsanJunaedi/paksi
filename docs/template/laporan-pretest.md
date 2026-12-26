# LAPORAN PENGUJIAN KEAMANAN
[Nama Proyek]
[Nama Klien]  |  Laporan Pretest  |  Versi [N]  |  [Tanggal]

## DAFTAR ISI
[Disusun otomatis]

## DETAIL DOKUMEN
| Keterangan | Isi |
|---|---|
| Nama dokumen | Laporan Pengujian Keamanan [Nama Proyek] |
| Nomor dokumen | PAKSI-[id proyek]-PRETEST-V[N] |
| Klien | [Nama Klien] |
| Jenis laporan | Pretest |
| Status | [Draf / Disetujui] |

## OTORITAS DOKUMEN
| Peran | Nama | Tanggal | Tanda tangan |
|---|---|---|---|
| Penguji (Red Team) | [Nama] | [Tanggal temuan terakhir diterima] | |
| Penyusun (Technical Writer) | [Nama] | [Tanggal diajukan] | |
| Penyetuju (PM) | [Nama] | [Tanggal disetujui] | |
| Penyetuju (Klien) | | | |

## VERSI DOKUMEN
| Versi | Tanggal | Penyusun | Keterangan |
|---|---|---|---|
| [N] | [Tanggal] | [Nama] | [Versi awal / Revisi] |

## TIM PENGUJI
| Nama | Peran |
|---|---|
| [Nama] | [Red Team / Technical Writer / Project Manager] |

## 1. RINGKASAN EKSEKUTIF
[2-4 kalimat untuk pembaca non-teknis: apa yang diuji, jumlah temuan, risiko terpenting, dan tindakan yang paling mendesak. Hindari istilah teknis dan klaim yang tidak didukung temuan.]

### 1.1 Ruang Lingkup Pekerjaan
**Metode:** [Black box / Grey box / White box]
**Dasar scope:** versi [N], disetujui [Tanggal]
**Target yang diuji:**
- [Target in-scope] ([tipe])
**Di luar ruang lingkup:**
- [Target atau aktivitas yang dilarang]

### 1.2 Lokasi dan Jadwal Pekerjaan
| Kegiatan | Mulai | Selesai | Lokasi |
|---|---|---|---|
| Pengujian | [Tanggal mulai] | [Tanggal selesai] | [Diisi Technical Writer] |

### 1.3 Penilaian Tingkat Risiko
| Tingkat | Skor CVSS 4.0 | Arti | Saran waktu perbaikan |
|---|---|---|---|
| Critical | 9.0 - 10.0 | Bisa langsung dimanfaatkan dengan dampak sangat besar pada sistem atau data. | 7 hari |
| High | 7.0 - 8.9 | Dampak besar, atau mudah dimanfaatkan dengan syarat ringan. | 14 hari |
| Medium | 4.0 - 6.9 | Dampak terbatas, atau perlu syarat tertentu. | 30 hari |
| Low | 0.1 - 3.9 | Dampak kecil dan sulit dimanfaatkan sendirian. | 90 hari |
| Info | 0.0 | Bukan kelemahan langsung, tetapi layak diperbaiki. | Opsional |

### 1.4 Standar dan Acuan
[Teks tetap sesuai metode: informasi dan akses awal yang dimiliki penguji.] Pengujian dilakukan manual oleh Red Team.
- CVSS 4.0 untuk menghitung tingkat risiko
- [Standar pengujian, diisi Technical Writer]

### 1.5 Ringkasan Temuan
| Critical | High | Medium | Low | Info | Total |
|---|---|---|---|---|---|
| [n] | [n] | [n] | [n] | [n] | [n] |

[Grafik temuan menurut severity]

| No | Judul | Target | Severity | Status |
|---|---|---|---|---|
| 2.1.1 | [Judul temuan] | [Target] | [Tingkat] | Open |

## 2. DETAIL TEKNIS TEMUAN
### 2.1 Detail Temuan
#### 2.1.1 [Judul temuan]
| Keterangan | Isi |
|---|---|
| ID | #[id] |
| Kategori OWASP | [Diisi Technical Writer] |
| Tingkat risiko | [Tingkat] |
| Skor CVSS 4.0 | [Skor] |
| Vektor CVSS | [Vektor] |
| Tanggal dilaporkan | [Tanggal pertama dikirim] |
| Status | Open |

##### Deskripsi
[Kelemahan apa yang ada dan mengapa terjadi, hanya dari isi temuan.]
##### Endpoint Terdampak
- [Target temuan]
##### Narasi Pengujian
1. [Langkah]
2. [Hasil yang membuktikan kelemahan]

[Gambar evidence]
Gambar 1.1. [Keterangan evidence]
##### Dampak
[Akibat bagi sistem, data, atau bisnis klien.]
##### Rekomendasi
[Saran perbaikan dari Red Team, atau tindakan perbaikan yang spesifik]
##### Referensi
[Tautan atau nama acuan, diisi Technical Writer]
##### Verifikasi
Belum diuji ulang.

[Ulangi susunan 2.1.1 untuk setiap temuan, urut dari severity tertinggi.]

## 3. REKOMENDASI
| Prioritas | Temuan | Tindakan |
|---|---|---|
| 1 | 2.1.1 [Judul] | [Tindakan singkat] |

## 4. KESIMPULAN
[2-3 kalimat: kondisi keamanan saat pretest dan langkah berikutnya, yaitu perbaikan oleh klien lalu retest.]
Hasil ini berlaku untuk target, metode, dan periode yang tertulis di laporan ini.

| Aspek | Hasil |
|---|---|
| Kerahasiaan | [Nomor temuan yang berdampak] |
| Integritas | [Nomor temuan yang berdampak] |
| Ketersediaan | [Nomor temuan yang berdampak] |
