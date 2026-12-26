# LAPORAN PENGUJIAN KEAMANAN
[Nama Proyek]
[Nama Klien]  |  Laporan Final  |  Versi [N]  |  [Tanggal]

## KENDALI DOKUMEN
| Peran | Nama | Tanggal |
|---|---|---|
| Penguji (Red Team) | [Nama] | [Tanggal temuan terakhir diterima] |
| Penyusun (Technical Writer) | [Nama] | [Tanggal diajukan] |
| Penyetuju (PM) | [Nama] | [Tanggal disetujui] |

## 1. RINGKASAN EKSEKUTIF
[2-4 kalimat untuk pembaca non-teknis: apa yang diuji, berapa temuan pretest yang sudah diperbaiki, dan risiko yang masih tersisa.]

| Severity | Pretest | Diperbaiki | Sebagian | Belum |
|---|---|---|---|---|
| Critical | [n] | [n] | [n] | [n] |
| High | [n] | [n] | [n] | [n] |
| Medium | [n] | [n] | [n] | [n] |
| Low | [n] | [n] | [n] | [n] |
| Info | [n] | [n] | [n] | [n] |
| Total | [n] | [n] | [n] | [n] |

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

## 4. STATUS AKHIR TEMUAN
**Acuan:** Laporan Pretest versi [N], [Tanggal]
**Tanggal retest:** [Tanggal]

| No | Judul | Target | Severity | Hasil retest |
|---|---|---|---|---|
| 5.1 | [Judul temuan] | [Target] | [Tingkat] | [Diperbaiki / Sebagian / Belum] |
| 5.2 | [Judul temuan] | [Target] | [Tingkat] | [Diperbaiki / Sebagian / Belum] |

## 5. DETAIL TEMUAN
### 5.1 [Judul temuan]
**ID:** #[id]  |  **Severity:** [Tingkat]  |  **Hasil retest:** [Diperbaiki / Sebagian / Belum]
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
**Verifikasi retest**
[Apa yang diuji ulang dan apa hasilnya.]
[Gambar evidence retest]
Gambar 1.2. [Keterangan evidence retest]

### 5.2 [Judul temuan]
[Ulangi susunan 5.1 untuk setiap temuan, urut dari severity tertinggi.]

## 6. RISIKO YANG TERSISA
| Temuan | Severity | Tindak lanjut |
|---|---|---|
| [Temuan berstatus Sebagian atau Belum] | [Tingkat] | [Tindakan lanjutan] |

[Kalau semua sudah diperbaiki, tulis: Tidak ada temuan terbuka dari ruang lingkup ini.]

## 7. KESIMPULAN
[2-3 kalimat: perubahan kondisi keamanan dari pretest ke retest dan saran pemeliharaan.]

Hasil ini berlaku untuk target, metode, dan periode yang tertulis di laporan ini.
