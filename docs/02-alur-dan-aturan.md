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
