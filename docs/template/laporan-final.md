# LAPORAN PENGUJIAN KEAMANAN
[Nama Proyek]
[Nama Klien]  |  Laporan [Retest / Final]  |  Versi [N]  |  [Tanggal]

## DAFTAR ISI
[Disusun otomatis]

## DETAIL DOKUMEN
| Keterangan | Isi |
|---|---|
| Nama dokumen | Laporan Pengujian Keamanan [Nama Proyek] |
| Nomor dokumen | PAKSI-[id proyek]-[RETEST / FINAL]-V[N] |
| Klien | [Nama Klien] |
| Jenis laporan | [Retest / Final] |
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
[2-4 kalimat untuk pembaca non-teknis: apa yang diuji, berapa temuan yang sudah diperbaiki, dan risiko yang masih terbuka. Hindari istilah teknis dan klaim yang tidak didukung temuan.]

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
| Retest | [Tanggal pertama] | [Tanggal terakhir] | [Diisi Technical Writer] |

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
**Acuan:** Laporan Pretest versi [N], disetujui [Tanggal]
**Retest terakhir:** [Tanggal]

| Severity | Ditemukan | Diperbaiki | Sebagian | Belum diperbaiki | Belum diuji ulang |
|---|---|---|---|---|---|
| Critical | [n] | [n] | [n] | [n] | [n] |
| High | [n] | [n] | [n] | [n] | [n] |
| Medium | [n] | [n] | [n] | [n] | [n] |
| Low | [n] | [n] | [n] | [n] | [n] |
| Info | [n] | [n] | [n] | [n] | [n] |
| Total | [n] | [n] | [n] | [n] | [n] |

[Grafik temuan yang masih terbuka menurut severity]

| No | Judul | Target | Severity | Hasil retest | Status |
|---|---|---|---|---|---|
| 2.1.1 | [Judul temuan] | [Target] | [Tingkat] | [Hasil] | [Open / Closed] |

[Kalau belum ada retest sama sekali, bagian ini sama dengan laporan pretest. Acuan hanya ada kalau pretest sudah disetujui.]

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
| Ditemukan saat | [Pretest / Retest (temuan baru)] |
| Status | [Open / Closed] |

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
**Hasil retest:** [Diperbaiki / Sebagian / Belum diperbaiki], [Tanggal]
[Apa yang diuji ulang dan apa hasilnya.]
[Gambar bukti retest]
Gambar 1.2. [Nama file bukti retest]

[Ulangi susunan 2.1.1 untuk setiap temuan, urut dari severity tertinggi.]

## 3. REKOMENDASI
| Prioritas | Temuan | Tindakan |
|---|---|---|
| 1 | [Hanya temuan yang masih Open] | [Tindakan singkat] |

[Kalau semua sudah diperbaiki: Tidak ada temuan terbuka dari ruang lingkup ini.]

## 4. KESIMPULAN
[2-3 kalimat: perubahan sejak pretest, temuan yang masih terbuka, dan saran pemeliharaan.]
Hasil ini berlaku untuk target, metode, dan periode yang tertulis di laporan ini.

| Aspek | Hasil |
|---|---|
| Kerahasiaan | [Nomor temuan terbuka yang berdampak] |
| Integritas | [Nomor temuan terbuka yang berdampak] |
| Ketersediaan | [Nomor temuan terbuka yang berdampak] |
