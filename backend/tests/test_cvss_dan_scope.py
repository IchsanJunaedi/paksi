import pytest
from app.agen import GalatTool
from app.agen_scope import DrafAI, periksa_sumber, root_terlewat
from bantuan import TEMUAN, buat_proyek, buat_temuan, login, proyek_berjalan, upload
from test_laporan import generate, siap

HIGH = "CVSS:4.0/AV:N/AC:L/AT:N/PR:L/UI:N/VC:H/VI:N/VA:N/SC:N/SI:N/SA:N"
NOL = "CVSS:4.0/AV:N/AC:L/AT:N/PR:N/UI:N/VC:N/VI:N/VA:N/SC:N/SI:N/SA:N"


@pytest.mark.parametrize(("vektor", "skor", "severity"), [
    (HIGH, 7.1, "high"), (NOL, 0.0, "info"),
    ("CVSS:4.0/AV:N/AC:L/AT:N/PR:N/UI:N/VC:H/VI:H/VA:H/SC:H/SI:H/SA:H", 10.0, "critical"),
    ("CVSS:4.0/AV:N/AC:L/AT:N/PR:N/UI:N/VC:L/VI:L/VA:N/SC:N/SI:N/SA:N", 6.9, "medium"),
])  # fmt: skip
def test_skor_cvss(klien_http, vektor, skor, severity):
    login(klien_http, "redteam")
    assert klien_http.post("/api/cvss", json={"vektor": vektor}).json() == {"skor": skor, "severity": severity}


@pytest.mark.parametrize("vektor", ["", "CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:H", HIGH[:-5], HIGH + "/E:A", HIGH + "\n"])
def test_vektor_tidak_sah(klien_http, vektor):
    login(klien_http, "redteam")
    assert klien_http.post("/api/cvss", json={"vektor": vektor}).status_code == 422


def test_severity_temuan_dihitung_dari_cvss(klien_http):
    c = klien_http
    proyek_id = proyek_berjalan(c)
    t = buat_temuan(c, proyek_id, evidence=False, cvss_vektor=HIGH, severity="low", saran="Periksa pemilik data.")
    assert (t["severity"], t["cvss_skor"], t["saran"]) == ("high", 7.1, "Periksa pemilik data.")
    t = c.put(f"/api/temuan/{t['id']}", json={**TEMUAN, "cvss_vektor": NOL}).json()
    assert (t["severity"], t["cvss_skor"], t["saran"]) == ("info", 0.0, "")
    assert c.put(f"/api/temuan/{t['id']}", json={**TEMUAN, "cvss_vektor": "asal"}).status_code == 422


def test_cvss_dan_saran_masuk_laporan(klien_http):
    c = klien_http
    proyek_id, _ = siap(c, {"cvss_vektor": HIGH, "saran": "Periksa pemilik data di server."})
    isi = generate(c, proyek_id, pakai_ai=False).json()["laporan"][0]["isi_markdown"]
    assert "| Skor CVSS 4.0 | 7.1 |" in isi and HIGH in isi
    assert "##### Rekomendasi\n\nPeriksa pemilik data di server." in isi
    assert "| Kerahasiaan | Terdampak oleh temuan 2.1.1. |" in isi
    assert "| Integritas | Tidak ada temuan terbuka yang berdampak pada aspek ini. |" in isi


TEKS = """Root: https://api.contoh.test
GET /v1/pesanan
- /v1/profil
Jangan sentuh /v1/bayar dan www.contoh.test, di sana juga ada /admin."""


@pytest.mark.parametrize(("jenis", "nilai", "sah"), [
    ("in_scope", "https://api.contoh.test", True),
    ("in_scope", "https://api.contoh.test/v1/pesanan", True),
    ("in_scope", "https://api.contoh.test/v1/profil", True),
    ("dilarang", "https://api.contoh.test/v1/bayar", True),
    ("dilarang", "https://www.contoh.test/admin", True),
    ("in_scope", "https://www.contoh.test/admin", False),  # skema tidak tertulis, jangan ditebak
    ("in_scope", "https://api.contoh.test/v1/karangan", False),
    ("in_scope", "https://api.contoh.test/v1", False),
    ("in_scope", "https://lain.contoh.test/v1/profil", False),
])  # fmt: skip
def test_root_dan_endpoint_boleh_digabung(jenis, nilai, sah):
    draf = DrafAI(items=[{"jenis": jenis, "tipe": "url", "nilai": nilai}])
    if sah:
        periksa_sumber(draf, TEKS)
    else:
        with pytest.raises(GalatTool):
            periksa_sumber(draf, TEKS)


def test_url_tidak_boleh_dilonggarkan_menjadi_domain():
    domain = lambda n, jenis="in_scope": DrafAI(items=[{"jenis": jenis, "tipe": "domain", "nilai": n}])  # noqa: E731
    with pytest.raises(GalatTool):
        periksa_sumber(domain("api.contoh.test"), TEKS)
    periksa_sumber(domain("www.contoh.test"), "Boleh: www.contoh.test, *.contoh.test")
    periksa_sumber(domain("*.contoh.test"), "Boleh: https://a.contoh.test dan *.contoh.test")
    periksa_sumber(domain("api.contoh.test", "dilarang"), TEKS)  # larangan yang lebih luas tetap aman


def test_root_yang_terlewat_diingatkan():
    url = lambda *n: DrafAI(items=[{"jenis": "in_scope", "tipe": "url", "nilai": x} for x in n])  # noqa: E731
    assert root_terlewat(url("https://api.contoh.test/v1/profil"), TEKS) == ["https://api.contoh.test"]
    assert root_terlewat(url("https://api.contoh.test/v1/profil", "https://api.contoh.test/"), TEKS) == []
    assert root_terlewat(url("https://api.contoh.test/v1"), "Boleh: https://api.contoh.test/v1") == []


@pytest.mark.model_asli
def test_scope_kalimat_bebas_model_asli(klien_http):
    c = klien_http
    proyek_id = buat_proyek(c)
    r = upload(c, proyek_id, """Yang dites API toko, root https://api.contoh.test
endpointnya /v1/login, /v1/pesanan, /v1/profil. web https://shop.contoh.test juga boleh.
Yang jangan disentuh: /v1/bayar di API dan jangan DoS. Pengujian 5 sampai 16 Januari 2027.""").json()
    scope = r["proyek"]["scope_menunggu"]
    print("\n", scope["items"], scope["info_kurang"])
    boleh = {i["nilai"] for i in scope["items"] if i["jenis"] == "in_scope"}
    larang = {i["nilai"] for i in scope["items"] if i["jenis"] == "dilarang"}
    assert r["ai_berhasil"] and r["proyek"]["scope_berlaku"] is None  # tetap menunggu persetujuan PM
    assert {"https://api.contoh.test", "https://shop.contoh.test"} <= {b.rstrip("/") for b in boleh}
    assert "https://api.contoh.test/v1/bayar" in larang and not any("bayar" in b for b in boleh)
    assert scope["periode_mulai"] == "2027-01-05"
