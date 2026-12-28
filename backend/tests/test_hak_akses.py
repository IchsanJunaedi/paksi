"""Matriks hak akses seluruh API. Endpoint baru yang belum didaftarkan di sini membuat tes gagal."""

import pytest
from bantuan import DRAF, ITEMS, PNG, TEMUAN, login, tim
from test_laporan import generate, isi_penuh, siap

SEMUA = {"pm", "redteam", "tw"}
PUBLIK = {("POST", "/api/login"), ("POST", "/api/logout"), ("GET", "/api/demo"), ("POST", "/api/login-demo")}
# (metode, jalur): (peran yang boleh, apakah hanya untuk anggota proyek)
MATRIKS = {
    ("GET", "/api/saya"): (SEMUA, False),
    ("POST", "/api/cvss"): (SEMUA, False),
    ("GET", "/api/klien"): ({"pm"}, False),
    ("POST", "/api/klien"): ({"pm"}, False),
    ("GET", "/api/proyek"): (SEMUA, False),
    ("POST", "/api/proyek"): ({"pm"}, False),
    ("GET", "/api/proyek/{proyek_id}"): (SEMUA, True),
    ("PUT", "/api/proyek/{proyek_id}"): ({"pm"}, True),
    ("POST", "/api/proyek/{proyek_id}/anggota"): ({"pm"}, True),
    ("POST", "/api/proyek/{proyek_id}/scope"): ({"pm"}, True),
    ("PUT", "/api/scope/{scope_id}"): ({"pm"}, True),
    ("POST", "/api/scope/{scope_id}/setujui"): ({"pm"}, True),
    ("GET", "/api/proyek/{proyek_id}/temuan"): (SEMUA, True),
    ("POST", "/api/proyek/{proyek_id}/temuan"): ({"redteam"}, True),
    ("PUT", "/api/temuan/{temuan_id}"): ({"redteam"}, True),
    ("POST", "/api/temuan/{temuan_id}/kirim"): ({"redteam"}, True),
    ("POST", "/api/temuan/{temuan_id}/evidence"): ({"redteam"}, True),
    ("POST", "/api/temuan/{temuan_id}/retest"): ({"redteam"}, True),
    ("POST", "/api/temuan/{temuan_id}/komentar"): (SEMUA, True),
    ("DELETE", "/api/evidence/{evidence_id}"): ({"redteam"}, True),
    ("POST", "/api/temuan/{temuan_id}/terima"): ({"tw"}, True),
    ("POST", "/api/temuan/{temuan_id}/kembalikan"): ({"tw"}, True),
    ("GET", "/api/evidence/{evidence_id}"): (SEMUA, True),
    ("GET", "/api/proyek/{proyek_id}/laporan"): (SEMUA, True),
    ("POST", "/api/proyek/{proyek_id}/laporan/generate"): ({"tw"}, True),
    ("PUT", "/api/laporan/{laporan_id}"): ({"tw"}, True),
    ("POST", "/api/laporan/{laporan_id}/ajukan"): ({"tw"}, True),
    ("POST", "/api/laporan/{laporan_id}/setujui"): ({"pm"}, True),
    ("POST", "/api/laporan/{laporan_id}/kembalikan"): ({"pm"}, True),
    ("GET", "/api/laporan/{laporan_id}/pdf"): (SEMUA, True),
    ("GET", "/api/laporan/{laporan_id}/docx"): ({"tw"}, True),
    ("GET", "/api/audit"): ({"pm"}, False),
}
BADAN = {
    "/api/cvss": {"vektor": "CVSS:4.0/AV:N/AC:L/AT:N/PR:N/UI:N/VC:L/VI:L/VA:N/SC:N/SI:N/SA:N"},
    "/api/klien": {"nama": "X"},
    "/api/proyek": {"klien_id": 1, "nama": "X", "method": "grey_box", "deadline": "2027-01-01"},
    "/api/proyek/{proyek_id}": {"nama": "Diubah", "method": "grey_box", "deadline": "2027-01-01"},
    "/api/temuan/{temuan_id}/komentar": {"isi": "Tidak berhak"},
    "/api/proyek/{proyek_id}/anggota": {"pengguna_ids": []},
    "/api/scope/{scope_id}": {**{k: v for k, v in DRAF.items() if not k.endswith("_kutipan")}, "items": ITEMS[:1]},
    "/api/scope/{scope_id}/setujui": {},
    "/api/proyek/{proyek_id}/temuan": TEMUAN,
    "/api/temuan/{temuan_id}": {**TEMUAN, "judul": "Diubah pihak lain"},
    "/api/temuan/{temuan_id}/kembalikan": {"alasan": "Tidak berhak"},
    "/api/proyek/{proyek_id}/laporan/generate": {"pakai_ai": False},
    "/api/laporan/{laporan_id}": {"isi_markdown": "Diubah pihak lain"},
    "/api/laporan/{laporan_id}/kembalikan": {"alasan": "Tidak berhak"},
}
TABEL = "klien proyek anggota_proyek scope_versi scope_item temuan evidence komentar retest laporan laporan_temuan".split()


@pytest.fixture
def bahan(klien_http):
    """Satu proyek dengan temuan diterima dan laporan yang sudah diajukan."""
    c = klien_http
    proyek_id, (temuan_id,) = siap(c)
    l = isi_penuh(c, generate(c, proyek_id, pakai_ai=False).json()["laporan"][0])
    assert c.post(f"/api/laporan/{l['id']}/ajukan").status_code == 200
    return {
        "proyek_id": proyek_id,
        "temuan_id": temuan_id,
        "laporan_id": l["id"],
        "evidence_id": c.get(f"/api/proyek/{proyek_id}/temuan").json()[0]["evidence"][0]["id"],
        "scope_id": c.get(f"/api/proyek/{proyek_id}").json()["scope_berlaku"]["id"],
    }


def panggil(c, metode, jalur, bahan):
    url = jalur.format(**bahan)
    if jalur.endswith(("/scope", "/evidence")):
        nama = "s.md" if jalur.endswith("/scope") else "a.png"
        return c.request(metode, url, files={"file": (nama, PNG)})
    if jalur.endswith("/retest"):
        return c.request(metode, url, files={"file": ("a.png", PNG)}, data={"hasil": "belum", "catatan": "Tidak berhak"})
    return c.request(metode, url, json=BADAN.get(jalur) if metode != "GET" else None)


def isi_database(conn):
    isi = {t: conn.execute(f"SELECT md5(coalesce(string_agg(x::text, '|' ORDER BY x::text), '')) AS h FROM {t} x").fetchone()["h"] for t in TABEL}
    conn.rollback()
    return isi


def test_semua_endpoint_terdaftar(klien_http):
    skema = klien_http.get("/openapi.json").json()["paths"]
    ada = {(m.upper(), jalur) for jalur, isi in skema.items() for m in isi}
    assert ada == set(MATRIKS) | PUBLIK


def test_peran_lain_ditolak_tanpa_mengubah_data(klien_http, conn, bahan):
    awal, diuji = isi_database(conn), 0
    for peran in sorted(SEMUA):
        login(klien_http, peran)
        for (metode, jalur), (boleh, _) in MATRIKS.items():
            if peran not in boleh:
                r = panggil(klien_http, metode, jalur, bahan)
                assert r.status_code == 403, (peran, metode, jalur, r.status_code)
                diuji += 1
    print("\nkombinasi peran dan endpoint yang ditolak:", diuji)
    assert isi_database(conn) == awal


def test_tanpa_login_ditolak(klien_http, conn, bahan):
    klien_http.post("/api/logout")
    awal = isi_database(conn)
    for metode, jalur in MATRIKS:
        r = panggil(klien_http, metode, jalur, bahan)
        assert r.status_code == 401, (metode, jalur, r.status_code)
    assert isi_database(conn) == awal


def test_bukan_anggota_ditolak(klien_http, conn, bahan):
    """Perannya benar, tetapi tidak di-assign ke proyek ini."""
    login(klien_http, "pm")
    tim(klien_http, bahan["proyek_id"])
    awal = isi_database(conn)
    for peran in ("redteam", "tw"):
        login(klien_http, peran)
        assert bahan["proyek_id"] not in [p["id"] for p in klien_http.get("/api/proyek").json()]
        for (metode, jalur), (boleh, anggota) in MATRIKS.items():
            if anggota and peran in boleh:
                r = panggil(klien_http, metode, jalur, bahan)
                assert r.status_code == 404, (peran, metode, jalur, r.status_code)
    assert isi_database(conn) == awal


def test_peran_yang_berhak_bisa_membaca(klien_http, bahan):
    """Kontrol: penolakan di atas bukan karena semua permintaan gagal."""
    for peran in sorted(SEMUA):
        login(klien_http, peran)
        for (metode, jalur), (boleh, _) in MATRIKS.items():
            if metode == "GET" and peran in boleh and not jalur.endswith("/pdf"):
                assert panggil(klien_http, metode, jalur, bahan).status_code == 200, (peran, jalur)


def test_ringkasan_proyek_per_peran(klien_http, bahan):
    def ringkas(peran):
        login(klien_http, peran)
        return next(p for p in klien_http.get("/api/proyek").json() if p["id"] == bahan["proyek_id"])

    rt, tw, pm = ringkas("redteam"), ringkas("tw"), ringkas("pm")
    assert rt["aset"] == {"url": 2, "ip": 1} and (rt["temuan_saya"], tw["temuan_saya"]) == (1, 0)
    assert rt["status_laporan"] is None and tw["status_laporan"] == pm["status_laporan"] == "diajukan"
    assert tw["temuan_belum_dilaporkan"] == 0
    klien_http.post(f"/api/laporan/{bahan['laporan_id']}/setujui")
    assert ringkas("redteam")["status_laporan"] == "disetujui"
