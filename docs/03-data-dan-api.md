# Data dan API (rancangan awal, boleh diusulkan perbaikan)

## Tabel
| Tabel | Kolom utama |
|---|---|
| pengguna | id, nama, email, password_hash, peran (pm, redteam, tw) |
| klien | id, nama |
| proyek | id, klien_id, nama, method (black_box, grey_box, white_box), deadline, status |
| anggota_proyek | proyek_id, pengguna_id |
| scope_versi | id, proyek_id, nomor_versi, file_asli, method, periode_mulai, periode_selesai, deadline, info_kurang, disetujui_oleh, disetujui_pada |
| scope_item | id, scope_versi_id, jenis (in_scope, dilarang), tipe (domain, url, ip, cidr, aplikasi, aktivitas), nilai |
| temuan | id, proyek_id, judul, target, deskripsi, langkah, dampak, saran, cvss_vektor (metrik dasar CVSS 4.0), severity (critical, high, medium, low, info; dihitung dari cvss_vektor kalau diisi), status, di_luar_scope, terkirim (isi saat ini sudah dikirim Red Team), dibuat_oleh |
| evidence | id, temuan_id, path, nama_file, keterangan, retest_id (terisi kalau bukti retest) |
| komentar | id, temuan_id, pengguna_id (kosong kalau AI), jenis (alasan, balasan), isi, dibuat_pada |
| retest | id, temuan_id, hasil (diperbaiki, sebagian, belum), catatan, dibuat_oleh, dibuat_pada |
| laporan | id, proyek_id, jenis (pretest, retest, final), versi (per jenis), laporan_acuan_id, scope_versi_id, nama_proyek dan method saat draf dibuat, isi_markdown, status, alasan_kembali, disetujui_oleh, disetujui_pada |
| laporan_temuan | laporan_id, temuan_id, salinan isi temuan saat draf dibuat |
| pemakaian_ai | tanggal, jumlah (permintaan ke model pada hari itu) |
| audit_log | id, waktu, aktor (pengguna atau ai), aksi, objek, detail |

## Endpoint
- POST /api/login ; POST /api/logout ; GET /api/saya (pengguna yang sedang login)
- GET, POST /api/klien
- GET, POST /api/proyek ; GET, PUT /api/proyek/{id} ; POST /api/proyek/{id}/anggota
- POST /api/proyek/{id}/scope (teks scope sebagai file .md) ; PUT /api/scope/{id} ; POST /api/scope/{id}/setujui
- GET, POST /api/proyek/{id}/temuan ; PUT /api/temuan/{id} ; POST /api/temuan/{id}/kirim
- POST /api/cvss (hitung skor dan severity dari vektor)
- POST /api/temuan/{id}/evidence ; GET, DELETE /api/evidence/{id} (wajib cek akses)
- POST /api/temuan/{id}/retest (khusus Red Team) ; POST /api/temuan/{id}/komentar (semua anggota proyek)
- POST /api/temuan/{id}/kembalikan ; POST /api/temuan/{id}/terima (khusus TW, pemeriksaan manual)
- GET /api/proyek/{id}/laporan (Red Team hanya menerima yang disetujui)
- POST /api/proyek/{id}/laporan/generate (jenis, pakai_ai) ; PUT /api/laporan/{id}
- POST /api/laporan/{id}/ajukan ; POST /api/laporan/{id}/setujui ; POST /api/laporan/{id}/kembalikan
- GET /api/laporan/{id}/pdf ; GET /api/laporan/{id}/docx (khusus TW)
- GET /api/demo (apakah mode demo aktif) ; POST /api/login-demo (404 kalau mode demo mati)
- GET /api/audit (khusus PM; saring dengan aktor dan proyek_id)

## Akun demo (dummy)
Satu akun per peran, dibuat oleh skrip seed. Password diambil dari .env.
