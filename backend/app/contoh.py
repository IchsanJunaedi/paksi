"""Data contoh karangan untuk mode demo. Semua nama, alamat, dan temuan fiktif (domain .test, IP dokumentasi).

Dibuat lewat fungsi yang sama dengan API, jadi semua aturan tetap berlaku. AI tidak dipanggil; langkah AI di audit
hanya ilustrasi dan ditandai contoh.
"""

from datetime import timedelta
from io import BytesIO

import psycopg
from PIL import Image, ImageDraw, ImageFont
from starlette.datastructures import UploadFile

from app.agen_scope import IsiScope, simpan_isi
from app.aturan_temuan import kembalikan, terima
from app.db import catat_audit
from app.kuota import hari_ini
from app.laporan import IsiLaporan, ajukan_laporan, setujui_laporan, simpan_laporan, temuan_terkirim, ubah_laporan
from app.markdown_laporan import FOLDER_FONT
from app.proyek import Anggota, KlienBaru, ProyekBaru, ambil_proyek, ambil_scope, atur_anggota, buat_klien, buat_proyek
from app.scope import Persetujuan, setujui_scope, versi_baru
from app.susun_laporan import kosong
from app.retest import catat_retest
from app.temuan import IsiTemuan, buat_temuan, tambah_evidence


def _gambar(judul: str, baris: list[str]) -> bytes:
    g = Image.new("RGB", (1000, 420), "#f5f6f8")
    d = ImageDraw.Draw(g)
    huruf = lambda n: ImageFont.truetype(str(FOLDER_FONT / "LiberationSans-Regular.ttf"), n)  # noqa: E731
    d.rectangle((0, 0, 1000, 56), fill="#1b2430")
    d.text((24, 14), judul, font=huruf(24), fill="white")
    for i, b in enumerate(baris):
        d.text((24, 84 + i * 40), b, font=huruf(22), fill="#1b2430")
    d.text((24, 376), "Gambar karangan untuk data contoh PAKSI", font=huruf(18), fill="#55606e")
    data = BytesIO()
    g.save(data, "PNG")
    return data.getvalue()


XSS = {
    "judul": "Stored XSS di kolom ulasan produk", "target": "https://shop.contoh.test/produk/ulasan", "severity": "high",
    "deskripsi": "Isi ulasan ditampilkan tanpa encoding, sehingga script yang tersimpan berjalan di browser pengunjung lain.",
    "langkah": "1. Login sebagai pembeli.\n2. Tulis ulasan berisi <script>alert(1)</script>.\n"
    "3. Buka halaman produk dari akun lain.\n4. Kotak alert muncul.",
    "dampak": "Penyerang bisa menjalankan aksi atas nama pengunjung.",
    "saran": "Terapkan output encoding pada isi ulasan sebelum ditampilkan.",
    "cvss_vektor": "CVSS:4.0/AV:N/AC:L/AT:N/PR:L/UI:P/VC:H/VI:H/VA:N/SC:L/SI:L/SA:N",
}  # fmt: skip
IDOR = {
    "judul": "Detail pesanan pelanggan lain bisa dibuka", "target": "https://api.contoh.test/pesanan", "severity": "high",
    "deskripsi": "API tidak memeriksa pemilik pesanan, sehingga nomor pesanan bisa diganti untuk melihat data orang lain.",
    "langkah": "1. Login sebagai pembeli A.\n2. Buka pesanan milik A.\n3. Ganti nomor pesanan dengan milik B.\n"
    "4. Nama dan alamat B tampil.",
    "dampak": "Data pribadi pelanggan bocor.",
    "saran": "Periksa kepemilikan pesanan di server pada setiap permintaan.",
    "cvss_vektor": "CVSS:4.0/AV:N/AC:L/AT:N/PR:L/UI:N/VC:H/VI:N/VA:N/SC:N/SI:N/SA:N",
}  # fmt: skip
LOGIN = {
    "judul": "Tidak ada batas percobaan di halaman login", "target": "https://pasien.contoh.test/masuk",
    "severity": "medium",
    "deskripsi": "Halaman login menerima percobaan password tanpa batas, sehingga password bisa ditebak.",
    "langkah": "1. Kirim 100 password salah untuk akun uji.\n2. Kirim password yang benar.\n3. Login tetap berhasil.",
    "dampak": "Akun dengan password lemah bisa diambil alih.",
    "cvss_vektor": "CVSS:4.0/AV:N/AC:L/AT:N/PR:N/UI:N/VC:L/VI:L/VA:N/SC:N/SI:N/SA:N",
}  # fmt: skip
SESI = {
    "judul": "Sesi tetap berlaku setelah logout", "target": "https://pasien.contoh.test/keluar", "severity": "low",
    "deskripsi": "Server tidak menghapus sesi saat pengguna logout, sehingga cookie lama masih bisa dipakai.",
    "langkah": "1. Login dan salin cookie sesi.\n2. Logout.\n3. Pakai cookie lama.\n4. Halaman pasien tetap terbuka.",
    "dampak": "Sesi di komputer bersama bisa dipakai orang lain.",
    "cvss_vektor": "CVSS:4.0/AV:L/AC:L/AT:P/PR:N/UI:N/VC:L/VI:L/VA:N/SC:N/SI:N/SA:N",
}  # fmt: skip
UNGGAH = {
    "judul": "Dokumen pinjaman bisa dibuka tanpa login", "target": "https://pinjam.contoh.test/dokumen",
    "severity": "critical",
    "deskripsi": "Alamat dokumen pinjaman bisa dibuka siapa pun tanpa sesi login.",
    "langkah": "1. Login dan salin alamat dokumen.\n2. Buka alamat itu di browser tanpa login.\n3. Dokumen tampil.",
    "dampak": "Dokumen identitas anggota koperasi terbuka untuk umum.",
    "cvss_vektor": "CVSS:4.0/AV:N/AC:L/AT:N/PR:N/UI:N/VC:H/VI:H/VA:N/SC:H/SI:N/SA:N",
}  # fmt: skip


ISIAN_TW = {
    "kategori OWASP Top 10": "Kontrol akses dan autentikasi",
    "lokasi pengujian": "Jarak jauh",
    "lokasi retest": "Jarak jauh",
    "standar pengujian yang dipakai": "OWASP Web Security Testing Guide",
    "tautan atau nama acuan": "- OWASP Web Security Testing Guide",
}


def _url(*nilai: str, jenis: str = "in_scope") -> list[dict]:
    return [{"jenis": jenis, "tipe": "url", "nilai": n} for n in nilai]


def isi_contoh(conn: psycopg.Connection) -> bool:
    """Hanya mengisi database yang belum punya proyek. Semua masuk dalam satu transaksi."""
    if conn.execute("SELECT 1 FROM proyek LIMIT 1").fetchone():
        return False
    awal = conn.execute("SELECT coalesce(max(id), 0) AS id FROM audit_log").fetchone()["id"]
    akun = {p["peran"]: p for p in conn.execute("SELECT id, nama, peran FROM pengguna WHERE email LIKE '%@paksi.test'")}
    pm, rt, tw = akun["pm"], akun["redteam"], akun["tw"]
    hari = lambda n: hari_ini() + timedelta(days=n)  # noqa: E731
    dos = {"jenis": "dilarang", "tipe": "aktivitas", "nilai": "Serangan denial of service"}

    def proyek(klien: str, nama: str, method: str, sisa: int) -> int:
        k = buat_klien(KlienBaru(nama=klien), conn, pm)
        p = buat_proyek(ProyekBaru(klien_id=k["id"], nama=nama, method=method, deadline=hari(sisa)), conn, pm)
        return p["id"]

    def scope(pid: int, isi: dict, setuju: bool = True) -> None:
        daftar = "\n".join(f"- {i['nilai']} ({'dalam scope' if i['jenis'] == 'in_scope' else 'dilarang'})" for i in isi["items"])
        sid = versi_baru(conn, pid, f"# Scope Pentest (DATA KARANGAN)\n\n{daftar}\n")
        conn.execute("UPDATE proyek SET status = 'menunggu_scope' WHERE id = %s", (pid,))
        catat_audit(conn, f"pengguna:{pm['id']}", "upload_scope", f"scope_versi:{sid}", {"file": "scope-contoh.md"})
        simpan_isi(conn, sid, IsiScope.model_validate(isi))
        catat_audit(conn, "ai", "tool:simpan_scope_draf", f"scope_versi:{sid}", {"berhasil": True, "hasil": "Draf tersimpan."})
        if setuju:
            setujui_scope(sid, Persetujuan(), conn, pm)
            atur_anggota(pid, Anggota(pengguna_ids=[rt["id"], tw["id"]]), conn, pm)

    def temuan(pid: int, isi: dict, status: str = "diterima", alasan: str = "") -> None:
        tid = buat_temuan(pid, IsiTemuan(**isi), conn, rt)["id"]
        if status == "draft":
            return
        if not alasan:
            gambar = _gambar(isi["target"], [isi["judul"], *isi["langkah"].split("\n")[-2:]])
            tambah_evidence(tid, UploadFile(BytesIO(gambar), filename="bukti.png"), conn, rt, "Hasil langkah terakhir")
        conn.execute("UPDATE temuan SET status = 'dikirim', terkirim = true WHERE id = %s", (tid,))
        catat_audit(conn, f"pengguna:{rt['id']}", "kirim_temuan", f"temuan:{tid}")
        if status == "diterima":
            terima(conn, tid, ["dikirim"])
            catat_audit(conn, "ai", "tool:terima_temuan", f"temuan:{tid}", {"berhasil": True, "hasil": "Temuan diterima."})
        elif status == "perlu_perbaikan":
            kembalikan(conn, tid, alasan, ["dikirim"], None)
            catat_audit(conn, "ai", "tool:minta_perbaikan", f"temuan:{tid}", {"berhasil": True, "hasil": alasan})

    def laporan(pid: int, ringkasan: str, kesimpulan: str, tindakan: dict[str, tuple[str, str]], jenis: str = "pretest") -> int:
        daftar = temuan_terkirim(conn, pid, jenis)
        narasi = {
            "ringkasan": ringkasan,
            "kesimpulan": kesimpulan,
            "rekomendasi": {t["id"]: {"tindakan": [tindakan[t["judul"]][0]], "singkat": tindakan[t["judul"]][1]} for t in daftar},
        }
        lid = simpan_laporan(conn, ambil_proyek(conn, pid, pm), ambil_scope(conn, pid, True), daftar, narasi, jenis)
        catat_audit(conn, "ai", "tool:simpan_draf_laporan", f"proyek:{pid}", {"berhasil": True, "hasil": "Draf tersimpan."})
        catat_audit(conn, f"pengguna:{tw['id']}", "generate_laporan", f"laporan:{lid}")
        # Bagian yang di aplikasi diisi TW dengan tangan.
        isi = conn.execute("SELECT isi_markdown FROM laporan WHERE id = %s", (lid,)).fetchone()["isi_markdown"]
        for petunjuk, nilai in ISIAN_TW.items():
            isi = isi.replace(kosong(petunjuk), nilai)
        ubah_laporan(lid, IsiLaporan(isi_markdown=isi), conn, tw)
        ajukan_laporan(lid, conn, tw)
        return lid

    # 1. Sedang berjalan, dengan temuan di setiap status
    p = proyek("PT Toko Contoh Digital", "Aplikasi toko online", "grey_box", 6)
    scope(p, {
        "method": "grey_box", "periode_mulai": hari(-7), "periode_selesai": hari(3), "deadline": hari(6),
        "items": [*_url("https://shop.contoh.test", "https://api.contoh.test"),
                  *_url("https://payment.contoh.test", jenis="dilarang"), dos],
    })  # fmt: skip
    temuan(p, XSS)
    temuan(p, IDOR, "dikirim")
    temuan(p, {**XSS, "judul": "Pesan error menampilkan detail database", "target": "https://shop.contoh.test/cari",
               "severity": "low", "cvss_vektor": None, "saran": "", "deskripsi": "Pencarian dengan tanda kutip menampilkan pesan error database.",
               "langkah": "1. Cari dengan satu tanda kutip.\n2. Pesan error muncul.", "dampak": ""},
           "perlu_perbaikan", "Belum ada evidence. Lampirkan minimal satu tangkapan layar pesan error.")  # fmt: skip
    temuan(p, {**SESI, "target": "https://api.contoh.test/keluar"}, "draft")

    # 2. Laporan menunggu persetujuan PM
    p = proyek("Koperasi Contoh Sejahtera", "Portal pinjaman anggota", "black_box", 2)
    scope(p, {"method": "black_box", "periode_mulai": hari(-14), "periode_selesai": hari(-2), "deadline": hari(2),
              "items": [*_url("https://pinjam.contoh.test"), dos]})  # fmt: skip
    temuan(p, UNGGAH)
    laporan(
        p,
        "Pengujian portal pinjaman menemukan satu kelemahan berisiko sangat tinggi: dokumen anggota bisa dibuka tanpa "
        "login. Akses dokumen perlu ditutup secepatnya.",
        "Saat pretest, dokumen anggota masih terbuka untuk umum. Setelah klien memperbaikinya, lakukan retest.",
        {UNGGAH["judul"]: ("Periksa sesi login dan kepemilikan dokumen pada setiap permintaan.", "Wajibkan login untuk membuka dokumen.")},
    )

    # 3. Selesai, PDF bisa diunduh
    p = proyek("Klinik Contoh Sehat", "Portal pasien", "white_box", -4)
    scope(p, {"method": "white_box", "periode_mulai": hari(-25), "periode_selesai": hari(-12), "deadline": hari(-4),
              "items": [*_url("https://pasien.contoh.test"), dos]})  # fmt: skip
    temuan(p, LOGIN)
    temuan(p, SESI)
    tindakan = {
        LOGIN["judul"]: ("Batasi percobaan login per akun dan per alamat IP.", "Batasi percobaan login."),
        SESI["judul"]: ("Hapus sesi di server saat pengguna logout.", "Matikan sesi saat logout."),
    }
    lid = laporan(
        p,
        "Pengujian portal pasien menemukan dua kelemahan: satu berisiko sedang dan satu berisiko rendah. Yang perlu "
        "didahulukan adalah membatasi percobaan login supaya akun pasien tidak mudah ditebak.",
        "Saat pretest, akun pasien masih bisa ditebak lewat percobaan berulang. Setelah perbaikan, lakukan retest.",
        tindakan,
    )
    setujui_laporan(lid, conn, pm)
    retest = {
        LOGIN["judul"]: ("diperbaiki", "Setelah 5 password salah, akun terkunci 15 menit. Password yang benar ikut ditolak."),
        SESI["judul"]: ("sebagian", "Cookie lama ditolak di halaman utama, tetapi masih bisa membuka halaman profil."),
    }
    for t in temuan_terkirim(conn, p):
        hasil, catatan = retest[t["judul"]]
        gambar = _gambar(t["target"], [f"Retest: {t['judul']}", catatan[:80]])
        catat_retest(t["id"], hasil, catatan, [UploadFile(BytesIO(gambar), filename="retest.png")], conn, rt)
    lid = laporan(
        p,
        "Retest portal pasien menunjukkan satu dari dua kelemahan sudah diperbaiki. Yang tersisa berisiko rendah: sesi "
        "belum sepenuhnya berakhir setelah logout.",
        "Percobaan login sekarang sudah dibatasi. Satu temuan berisiko rendah masih terbuka dan perlu diselesaikan.",
        tindakan,
        "final",
    )
    setujui_laporan(lid, conn, pm)

    # 4. Scope menunggu persetujuan, deadline belum tertulis
    p = proyek("PT Kurir Contoh Cepat", "Aplikasi pelacakan paket", "grey_box", 21)
    scope(p, {"method": "grey_box", "periode_mulai": hari(5), "periode_selesai": hari(14),
              "items": [*_url("https://lacak.contoh.test"), dos]}, setuju=False)  # fmt: skip

    # 5. Baru dibuat, deadline sudah lewat
    proyek("Kampus Contoh Nusantara", "Situs pendaftaran mahasiswa", "black_box", -1)

    conn.execute("UPDATE audit_log SET detail = detail || '{\"contoh\": true}' WHERE id > %s", (awal,))
    return True
