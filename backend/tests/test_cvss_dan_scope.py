import pytest
from bantuan import ITEMS, TEMUAN, buat_temuan, login, proyek_berjalan, tim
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
    assert "| Integritas | Tidak ada temuan yang berdampak pada aspek ini. |" in isi


def proyek_baru(c, scope):
    login(c, "pm")
    klien = c.post("/api/klien", json={"nama": "PT Toko Contoh Digital"}).json()["id"]
    return c.post("/api/proyek", json={"klien_id": klien, "nama": "Langsung", "method": "grey_box",
                                       "deadline": "2027-01-20", "scope": scope})  # fmt: skip


def test_scope_diisi_saat_membuat_proyek_langsung_berlaku(klien_http):
    c = klien_http
    r = proyek_baru(c, {"items": ITEMS, "periode_mulai": "2027-01-05", "periode_selesai": "2027-01-16"})
    assert r.status_code == 201 and r.json()["status"] == "berjalan"
    p = c.get(f"/api/proyek/{r.json()['id']}").json()
    assert p["scope_menunggu"] is None and p["scope_berlaku"]["items"] == ITEMS
    tim(c, p["id"], "redteam")
    login(c, "redteam")
    assert c.post(f"/api/proyek/{p['id']}/temuan", json=TEMUAN).status_code == 201
    luar = c.post(f"/api/proyek/{p['id']}/temuan", json={**TEMUAN, "target": "https://payment.contoh.test/x"})
    assert luar.status_code == 422  # larangan dari PM tetap menang


@pytest.mark.parametrize("items", [[], ITEMS[3:4], [{"jenis": "in_scope", "tipe": "url", "nilai": "bukan url"}]])
def test_scope_awal_yang_salah_tidak_menyisakan_proyek(klien_http, items):
    c = klien_http
    login(c, "pm")
    sebelum = len(c.get("/api/proyek").json())
    assert proyek_baru(c, {"items": items}).status_code == 422
    assert len(c.get("/api/proyek").json()) == sebelum
