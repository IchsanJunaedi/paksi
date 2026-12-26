# LAPORAN PENGUJIAN KEAMANAN
[Nama Proyek]
[Nama Klien]  |  Laporan Pretest  |  Versi [N]  |  [Tanggal]

## KENDALI DOKUMEN
| Peran | Nama | Tanggal |
|---|---|---|
| Penguji (Red Team) | [Nama] | [Tanggal temuan terakhir diterima] |
| Penyusun (Technical Writer) | [Nama] | [Tanggal diajukan] |
| Penyetuju (PM) | [Nama] | [Tanggal disetujui] |

## 1. RINGKASAN EKSEKUTIF
[2-4 kalimat untuk pembaca non-teknis: apa yang diuji, jumlah temuan, risiko terpenting, dan tindakan yang paling mendesak. Hindari istilah teknis dan klaim yang tidak didukung temuan.]

| Critical | High | Medium | Low | Info | Total |
|---|---|---|---|---|---|
| [n] | [n] | [n] | [n] | [n] | [n] |

## 2. RUANG LINGKUP
**Metode:** [Black box / Grey box / White box]
**Periode pengujian:** [Tanggal mulai] sampai [Tanggal selesai]
**Dasar scope:** versi [N], disetujui [Tanggal]
**Target yang diuji:**
- [Target in-scope] ([tipe])
- [Target in-scope] ([tipe])
**Di luar ruang lingkup:**
- [Target atau aktivitas yang dilarang]

## 3. METODOLOGI
[Teks tetap sesuai metode: informasi dan akses awal yang dimiliki penguji.]
Pengujian dilakukan manual oleh Red Team pada target di atas. Setiap temuan diperiksa terhadap scope, kelengkapan evidence, dan duplikasi sebelum masuk laporan.

| Tingkat | Arti | Saran waktu perbaikan |
|---|---|---|
| Critical | Bisa langsung dimanfaatkan dengan dampak sangat besar pada sistem atau data. | 7 hari |
| High | Dampak besar, atau mudah dimanfaatkan dengan syarat ringan. | 14 hari |
| Medium | Dampak terbatas, atau perlu syarat tertentu. | 30 hari |
| Low | Dampak kecil dan sulit dimanfaatkan sendirian. | 90 hari |
| Info | Bukan kelemahan langsung, tetapi layak diperbaiki. | Opsional |

## 4. RINGKASAN TEMUAN
| No | Judul | Target | Severity |
|---|---|---|---|
| 5.1 | [Judul temuan] | [Target] | [Tingkat] |
| 5.2 | [Judul temuan] | [Target] | [Tingkat] |

## 5. DETAIL TEMUAN
### 5.1 [Judul temuan]
**ID:** #[id]  |  **Severity:** [Tingkat]
**Target:** [URL / host / IP]
**Deskripsi**
[Kelemahan apa yang ada dan mengapa terjadi, hanya dari isi temuan.]
**Langkah reproduksi**
1. [Langkah]
2. [Langkah]
3. [Hasil yang membuktikan kelemahan]
**Evidence**
[Gambar evidence]
Gambar 1.1. [Keterangan evidence]
**Dampak**
[Akibat bagi sistem, data, atau bisnis klien.]
**Rekomendasi**
- [Tindakan perbaikan yang spesifik]

### 5.2 [Judul temuan]
[Ulangi susunan 5.1 untuk setiap temuan, urut dari severity tertinggi.]

## 6. PRIORITAS PERBAIKAN
| Prioritas | Temuan | Tindakan |
|---|---|---|
| 1 | 5.1 [Judul] | [Tindakan singkat] |
| 2 | 5.2 [Judul] | [Tindakan singkat] |

## 7. KESIMPULAN
[2-3 kalimat: kondisi keamanan saat pretest dan langkah berikutnya, yaitu perbaikan oleh klien lalu retest.]

Hasil ini berlaku untuk target, metode, dan periode yang tertulis di laporan ini.
