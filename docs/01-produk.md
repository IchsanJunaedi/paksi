# Produk

## Masalah
Scope pentest dikirim sebagai file .md dan dibahas di Microsoft Teams serta grup WhatsApp.
Akibat yang diduga (BELUM divalidasi dengan angka): informasi tercecer, status sulit dilacak,
risiko menguji di luar scope, penyusunan laporan lama.

## Pelanggan utama
Konsultan keamanan siber yang menangani banyak proyek pentest klien.

## Peran
| Peran | Tugas |
|---|---|
| PM | membuat klien dan proyek, menulis scope, assign tim, menyetujui scope dan laporan |
| Red Team | melihat scope, method, deadline; input temuan dan evidence |
| Technical Writer (TW) | generate dan edit draf laporan, mengembalikan temuan yang kurang |

## Fitur wajib (MVP)
1. Login sesuai peran
2. PM: klien dan proyek (nama, method, deadline), bisa diubah setelah dibuat
3. PM: tulis scope di satu kotak teks saat membuat proyek (root, endpoint, larangan, periode), atau muat dari file .md. AI memilah target dan larangan, lalu PM memeriksa dan menyetujui
4. PM: assign anggota tim
5. Dashboard status proyek dan deadline
6. Red Team: satu halaman berisi scope, nama perusahaan, method, deadline
7. Red Team: input temuan (target dari scope PM, CVSS 4.0, judul, deskripsi, langkah reproduksi, impact, saran perbaikan, evidence); gambar evidence tampil langsung dan yang salah unggah bisa dihapus
8. AI memeriksa temuan: scope, duplikat, kelengkapan
9. TW: generate draf laporan pretest, retest, atau final, edit, atau kembalikan temuan ke Red Team dengan alasan
10. TW mengunduh draf sebagai DOCX (template yang sudah terisi data Red Team dan PM); PM menyetujui laporan, lalu export PDF
11. Audit trail untuk aksi manusia dan AI
12. Red Team: mencatat hasil retest per temuan (diperbaiki, sebagian, belum) dengan catatan dan bukti
13. Komentar dua arah di tiap temuan antara Red Team, TW, dan PM

## Kalau masih ada waktu
Checklist tes per jenis target, pengingat deadline.

## Tidak dibuat
Scan atau exploit otomatis, bounty, pembayaran, Blue Team, akun klien, pendaftaran publik, chat internal.
