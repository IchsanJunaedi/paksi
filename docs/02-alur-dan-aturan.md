# Alur dan aturan

## Alur utama
1. PM membuat klien dan proyek, dan bisa langsung menulis deskripsi scope di formulir yang sama.
2. Deskripsi scope ditulis bebas atau dimuat dari file .md, juga bisa menyusul di halaman proyek. AI mengekstrak target, larangan, method, jadwal. Yang tidak ada ditandai kosong dan ditanyakan.
3. PM memperbaiki bila perlu, lalu menyetujui scope. PM assign tim.
4. Red Team input temuan dan evidence, lalu mengirim.
5. AI memeriksa. Lolos: diterima. Kurang: Red Team diminta melengkapi dengan alasan. Semua temuan yang dikirim langsung masuk antrean TW.
6. TW meminta draf laporan, mengedit, lalu mengajukan.
7. PM menyetujui atau mengembalikan dengan alasan.
8. Setelah disetujui, PDF bisa diunduh.
9. Setelah klien memperbaiki, Red Team menguji ulang dan mencatat hasilnya di tiap temuan. Temuan baru bisa langsung dikirim tanpa PM mengisi scope lagi, selama targetnya di dalam scope.
10. TW membuat laporan retest atau final. Urutannya bebas: dari pretest langsung ke final, lewat retest, atau final sejak awal.

## Status
- Proyek: draft -> menunggu_scope -> berjalan -> review_laporan -> selesai
- Temuan: draft -> dikirim -> perlu_perbaikan -> diterima
- Laporan: draf -> diajukan -> dikembalikan -> disetujui

## Aturan yang dipaksa oleh KODE (bukan oleh AI)
- Temuan hanya bisa dibuat setelah scope disetujui.
- Hasil pilahan AI baru berlaku setelah diperiksa dan disetujui PM, minimal satu target in-scope.
- Nilai dari AI harus tertulis di teks scope. Root dan endpoint boleh digabung menjadi satu URL kalau keduanya tertulis. Target yang tertulis sebagai URL tidak boleh dicatat sebagai domain saja, karena itu melonggarkan scope.
- Kalau CVSS diisi, severity temuan dihitung kode dari vektor CVSS 4.0 (skor 0 menjadi Info). Kalau tidak, Red Team memilih severity sendiri.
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
- Draf laporan dan DOCX memuat semua temuan yang sudah dikirim Red Team dan tidak ditandai di luar scope, tanpa menunggu diterima. Temuan yang dikembalikan TW, atau diubah dan belum dikirim ulang, tidak ikut.
- Laporan baru bisa diajukan ke PM setelah semua temuan di dalamnya diterima, oleh AI atau TW.
- Red Team dan TW hanya melihat proyek yang di-assign kepadanya. PM melihat semua proyek.
- PDF hanya bisa diunduh setelah laporan disetujui.
- TW bisa mengunduh DOCX sejak draf. Perubahan di Word tidak kembali ke PAKSI; yang disetujui PM adalah isi di aplikasi.
- Jenis laporan: pretest, retest, final. Versinya dihitung per jenis. Laporan retest butuh minimal satu hasil retest.
- Hasil retest hanya untuk temuan yang sudah diterima, wajib berisi catatan dan 1-5 bukti, dan tidak bisa diubah atau dihapus. Uji berikutnya dicatat sebagai retest baru; laporan memakai yang terakhir.
- Temuan berstatus Closed hanya kalau retest terakhirnya "diperbaiki". Hasil sebagian, belum, atau belum diuji ulang tetap Open.
- Laporan retest dan final membandingkan dengan pretest terakhir yang disetujui, kalau ada. Temuan yang tidak ada di pretest itu ditandai temuan baru.
- Hasil retest baru membuat draf retest dan final harus dibuat ulang, tetapi tidak memengaruhi draf pretest.
- Evidence bisa dihapus Red Team selama belum ada di laporan yang diajukan atau disetujui. Temuan yang sudah diterima turun ke perlu_perbaikan.
- PM bisa mengubah nama, method, dan deadline proyek, kecuali saat ada laporan menunggu keputusannya. Kalau method berubah, draf laporan harus dibuat ulang. Laporan yang disetujui tetap memakai nama dan method lama.
- Komentar di temuan tidak mengubah status temuan.
- Laporan tidak bisa diajukan atau disetujui kalau ada temuannya yang berubah, turun status, atau menjadi di luar scope sejak draf dibuat. TW harus generate ulang.
- Laporan yang sudah disetujui tidak bisa diubah. Perbaikan dibuat sebagai versi baru.
- Laporan diajukan: proyek menjadi review_laporan. Dikembalikan: proyek kembali ke berjalan. Disetujui: proyek menjadi selesai, dan kembali ke berjalan kalau ada temuan baru dikirim atau hasil retest dicatat.
- Susunan laporan mengikuti docs/template/. Tabel, scope, dan detail temuan disusun kode; AI hanya menulis draf ringkasan eksekutif, rekomendasi, dan kesimpulan. Kalau AI mati, bagian itu dikosongkan dan diisi TW. Rekomendasi di detail temuan memakai saran perbaikan Red Team kalau ada.
- Semua sub judul selalu ada di laporan. Kategori OWASP, referensi, lokasi, dan standar pengujian diisi TW; laporan tidak bisa diajukan selama masih ada tanda `[Diisi Technical Writer: ...]`.
- Saran waktu perbaikan di laporan: Critical 7 hari, High 14 hari, Medium 30 hari, Low 90 hari, Info opsional. Ini kebijakan PAKSI, bukan standar resmi.
- Di PDF, evidence PNG dan JPG tampil sebagai gambar. Evidence PDF dan TXT hanya disebut nama file dan keterangannya.
- TW bisa memilih menyusun laporan tanpa AI. Bagian yang biasanya ditulis AI dikosongkan dan wajib diisi sebelum diajukan.
- Red Team bisa melihat dan mengunduh laporan yang sudah disetujui, tetapi tidak melihat drafnya.
- Jejak audit hanya bisa dilihat PM, dan membedakan aksi manusia dan AI.
- Mode demo (MODE_DEMO=true) mengaktifkan masuk cepat ke akun demo tanpa password dan mengisi data contoh karangan kalau database belum punya proyek. Di luar mode demo keduanya mati.
- Jumlah permintaan ke model dibatasi per hari (WIB) untuk seluruh aplikasi lewat AI_BATAS_HARIAN, bawaannya 200. Kalau habis, pekerjaan dilanjutkan manual.
