# Alur dan aturan

## Alur utama
1. PM membuat klien dan proyek.
2. PM upload scope .md. AI mengekstrak target, larangan, method, jadwal. Yang tidak ada ditandai kosong dan ditanyakan.
3. PM memperbaiki bila perlu, lalu menyetujui scope. PM assign tim.
4. Red Team input temuan dan evidence, lalu mengirim.
5. AI memeriksa. Lolos: masuk antrean TW. Kurang: kembali ke Red Team dengan alasan.
6. TW meminta draf laporan, mengedit, lalu mengajukan.
7. PM menyetujui atau mengembalikan dengan alasan.
8. Setelah disetujui, PDF bisa diunduh.

## Status
- Proyek: draft -> menunggu_scope -> berjalan -> review_laporan -> selesai
- Temuan: draft -> dikirim -> perlu_perbaikan -> diterima
- Laporan: draf -> diajukan -> dikembalikan -> disetujui

## Aturan yang dipaksa oleh KODE (bukan oleh AI)
- Temuan hanya bisa dibuat setelah scope disetujui.
- Target temuan harus cocok dengan daftar target in-scope. Daftar larangan selalu menang.
- Pencocokan in-scope ketat: subdomain hanya ikut kalau ditulis `*.domain`, dan skema (http/https), port, serta path harus sesuai dengan URL di scope. Pencocokan larangan longgar: larangan domain juga berlaku untuk semua subdomainnya.
- Perubahan scope setelah disetujui membuat versi baru yang harus disetujui lagi.
- Isian PM di proyek tetap berlaku. Kalau method atau deadline di scope berbeda, perbedaannya ditampilkan dan PM memilih saat menyetujui; pilihan itu disimpan ke proyek sebagai nilai berlaku.
- Selama versi scope baru menunggu persetujuan, Red Team tetap memakai versi terakhir yang disetujui dan melihat peringatan bahwa ada scope baru menunggu persetujuan.
- Setelah versi scope baru disetujui, semua temuan proyek dicek ulang. Yang menjadi di luar scope ditandai dan tidak masuk laporan sebelum diperbaiki.
- Hanya PM yang bisa menyetujui scope dan laporan.
- Temuan tanpa evidence tidak bisa diterima.
- Semua Red Team di proyek boleh mengubah temuan, bukan hanya pembuatnya. Temuan berstatus dikirim terkunci selama diperiksa.
- Kalau temuan berstatus diterima diubah (isi, target, severity, atau evidence), statusnya turun ke perlu_perbaikan dan harus dikirim serta diperiksa ulang.
- Kalau AI gagal, TW memeriksa manual: menerima atau mengembalikan. TW juga bisa menerima temuan yang dikembalikan AI. Aturan kode tetap berlaku.
- Evidence hanya PNG, JPG, PDF, atau TXT, maksimal 5 MB per file dan 10 file per temuan. Hanya anggota proyek dan PM yang bisa mengunduhnya.
- Laporan hanya memuat temuan berstatus diterima dan tidak ditandai di luar scope.
- Red Team dan TW hanya melihat proyek yang di-assign kepadanya. PM melihat semua proyek.
- PDF hanya bisa diunduh setelah laporan disetujui.
- TW bisa mengunduh DOCX sejak draf. Perubahan di Word tidak kembali ke PAKSI; yang disetujui PM adalah isi di aplikasi.
- Jenis laporan: pretest, retest, final. MVP hanya membuat pretest; dua lainnya ditolak dengan pesan "belum tersedia".
- Laporan tidak bisa diajukan atau disetujui kalau ada temuannya yang berubah, turun status, atau menjadi di luar scope sejak draf dibuat. TW harus generate ulang.
- Laporan yang sudah disetujui tidak bisa diubah. Perbaikan dibuat sebagai versi baru.
- Laporan diajukan: proyek menjadi review_laporan. Dikembalikan: proyek kembali ke berjalan. Pretest disetujui: proyek menjadi selesai, dan kembali ke berjalan kalau nanti ada retest.
- Susunan laporan mengikuti docs/template/. Tabel, scope, dan detail temuan disusun kode; AI hanya menulis draf ringkasan eksekutif, rekomendasi, dan kesimpulan. Kalau AI mati, bagian itu dikosongkan dan diisi TW.
- Saran waktu perbaikan di laporan: Critical 7 hari, High 14 hari, Medium 30 hari, Low 90 hari, Info opsional. Ini kebijakan PAKSI, bukan standar resmi.
- Di PDF, evidence PNG dan JPG tampil sebagai gambar. Evidence PDF dan TXT hanya disebut nama file dan keterangannya.
- TW bisa memilih menyusun laporan tanpa AI. Bagian yang biasanya ditulis AI dikosongkan dan wajib diisi sebelum diajukan.
- Red Team bisa melihat dan mengunduh laporan yang sudah disetujui, tetapi tidak melihat drafnya.
- Jejak audit hanya bisa dilihat PM, dan membedakan aksi manusia dan AI.
- Mode demo (MODE_DEMO=true) mengaktifkan masuk cepat ke akun demo tanpa password dan mengisi data contoh karangan kalau database belum punya proyek. Di luar mode demo keduanya mati.
- Jumlah permintaan ke model dibatasi per hari (WIB) untuk seluruh aplikasi lewat AI_BATAS_HARIAN, bawaannya 200. Kalau habis, pekerjaan dilanjutkan manual.
