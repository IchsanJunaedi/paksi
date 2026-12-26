import pytest
from bantuan import PNG, TEMUAN, buat_proyek, buat_temuan, login, pasang_llm, proyek_berjalan, tambah_evidence, tim

TERIMA = [[("cek_target_dalam_scope", {}), ("baca_temuan", {}), ("cari_temuan_mirip", {})], [("terima_temuan", {})]]


def kirim(c, temuan_id):
    r = c.post(f"/api/temuan/{temuan_id}/kirim")
    assert r.status_code == 200, r.text
    return r.json()


def test_belum_ada_scope_disetujui(klien_http):
    proyek_id = buat_proyek(klien_http)
    tim(klien_http, proyek_id, "redteam")
    login(klien_http, "redteam")
    r = klien_http.post(f"/api/proyek/{proyek_id}/temuan", json=TEMUAN)
    assert r.status_code == 422 and "setelah scope disetujui" in r.json()["detail"]["pesan"]


@pytest.mark.parametrize(
    "target,potongan,aturan",
    [
        ("https://payment.contoh.test/bayar", "daftar larangan", ["https://payment.contoh.test"]),
        ("http://shop.contoh.test", "Host ada di scope", ["https://shop.contoh.test"]),
        ("https://dev.shop.contoh.test", "Subdomain tidak otomatis", ["https://shop.contoh.test"]),
        ("https://lain.test", "tidak ada di daftar", ["https://shop.contoh.test", "https://api.contoh.test", "203.0.113.10"]),
    ],
)
def test_target_ditolak_kode_dengan_alasan_dan_aturan(klien_http, conn, monkeypatch, target, potongan, aturan):
    proyek_id = proyek_berjalan(klien_http)
    palsu = pasang_llm(monkeypatch)
    r = klien_http.post(f"/api/proyek/{proyek_id}/temuan", json={**TEMUAN, "target": target})
    detail = r.json()["detail"]
    assert r.status_code == 422 and potongan in detail["pesan"]
    assert [a["nilai"] for a in detail["aturan"]] == aturan and detail["scope_versi"] == 1
    ada = buat_temuan(klien_http, proyek_id)["id"]
    assert klien_http.put(f"/api/temuan/{ada}", json={**TEMUAN, "target": target}).status_code == 422
    assert palsu.permintaan == []  # AI tidak dilibatkan


def test_ai_menerima_dan_langkahnya_tercatat(klien_http, conn, monkeypatch):
    proyek_id = proyek_berjalan(klien_http)
    t = buat_temuan(klien_http, proyek_id)["id"]
    palsu = pasang_llm(monkeypatch, *TERIMA)
    r = kirim(klien_http, t)
    assert r["ai_selesai"] and r["temuan"]["status"] == "diterima"
    assert len(palsu.permintaan) == 2  # berhenti begitu ada keputusan
    assert klien_http.post(f"/api/temuan/{t}/kirim").status_code == 409
    n = conn.execute("SELECT count(*) AS n FROM audit_log WHERE aktor = 'ai' AND objek = %s", (f"temuan:{t}",)).fetchone()
    assert n["n"] == 4


@pytest.mark.parametrize("evidence,ubah,potongan", [(False, {}, "evidence"), (True, {"langkah": ""}, "langkah"), (True, {"severity": None}, "severity")])
def test_ai_tidak_bisa_menerima_yang_kurang(klien_http, monkeypatch, evidence, ubah, potongan):
    t = buat_temuan(klien_http, proyek_berjalan(klien_http), evidence, **ubah)["id"]
    palsu = pasang_llm(monkeypatch, *TERIMA)
    r = kirim(klien_http, t)
    assert not r["ai_selesai"] and r["temuan"]["status"] == "dikirim"
    assert potongan in palsu.permintaan[-1][-1]["content"]


def test_ai_wajib_cek_duplikat_dan_id_duplikat_harus_nyata(klien_http, monkeypatch):
    proyek_id = proyek_berjalan(klien_http)
    lama = buat_temuan(klien_http, proyek_id)["id"]
    kirim(klien_http, lama)
    t = buat_temuan(klien_http, proyek_id, judul="Stored XSS pada ulasan produk")["id"]
    palsu = pasang_llm(
        monkeypatch,
        [("terima_temuan", {})],
        [("cari_temuan_mirip", {})],
        [("minta_perbaikan", {"alasan": "Sama persis", "duplikat_dari": 999999})],
        [("minta_perbaikan", {"alasan": "Kelemahan dan lokasi sama.", "duplikat_dari": lama})],
    )
    r = kirim(klien_http, t)["temuan"]
    assert "cari_temuan_mirip dulu" in palsu.permintaan[1][-1]["content"]
    assert r["status"] == "perlu_perbaikan"
    assert r["komentar"][0]["penulis"] == "AI" and f"temuan #{lama}" in r["komentar"][0]["isi"]


def _diterima(c, monkeypatch):
    t = buat_temuan(c, proyek_berjalan(c))["id"]
    pasang_llm(monkeypatch, *TERIMA)
    assert kirim(c, t)["temuan"]["status"] == "diterima"
    return t


@pytest.mark.parametrize(
    "ubah",
    [
        {"judul": "Judul baru"},
        {"target": "https://api.contoh.test/ulasan"},
        {"deskripsi": "Deskripsi baru"},
        {"langkah": "Langkah baru"},
        {"dampak": "Dampak baru"},
        {"severity": "low"},
        "evidence",
    ],
    ids=lambda u: u if isinstance(u, str) else next(iter(u)),
)
def test_mengubah_temuan_diterima_menurunkan_status(klien_http, conn, monkeypatch, ubah):
    c, t = klien_http, _diterima(klien_http, monkeypatch)
    if ubah == "evidence":
        r = tambah_evidence(c, t, "baru.png")
    else:
        r = c.put(f"/api/temuan/{t}", json={**TEMUAN, **ubah})
    assert r.status_code in (200, 201) and r.json()["status"] == "perlu_perbaikan"
    log = conn.execute("SELECT detail FROM audit_log WHERE objek = %s ORDER BY id DESC LIMIT 1", (f"temuan:{t}",)).fetchone()
    assert log["detail"]["status_lama"] == "diterima"
    pasang_llm(monkeypatch, *TERIMA)  # diperiksa ulang dari awal
    assert kirim(c, t)["temuan"]["status"] == "diterima"


def test_simpan_tanpa_perubahan_atau_gagal_tidak_menurunkan_status(klien_http, conn, monkeypatch):
    c, t = klien_http, _diterima(klien_http, monkeypatch)
    assert c.put(f"/api/temuan/{t}", json=TEMUAN).json()["status"] == "diterima"
    assert c.put(f"/api/temuan/{t}", json={**TEMUAN, "target": "https://lain.test"}).status_code == 422
    assert tambah_evidence(c, t, "a.html", b"x").status_code == 422
    assert conn.execute("SELECT status FROM temuan WHERE id = %s", (t,)).fetchone()["status"] == "diterima"


def test_yang_sedang_diperiksa_terkunci(klien_http):
    t = buat_temuan(klien_http, proyek_berjalan(klien_http))["id"]
    assert kirim(klien_http, t)["temuan"]["status"] == "dikirim"
    assert klien_http.put(f"/api/temuan/{t}", json={**TEMUAN, "severity": "low"}).status_code == 409
    assert tambah_evidence(klien_http, t).status_code == 409


def test_manual_saat_ai_mati(klien_http):
    """LLM dimatikan oleh fixture: TW tetap bisa mengembalikan dan menerima."""
    c = klien_http
    proyek_id = proyek_berjalan(c)
    t = buat_temuan(c, proyek_id, evidence=False)["id"]
    r = kirim(c, t)
    assert not r["ai_selesai"] and r["temuan"]["status"] == "dikirim"
    assert c.post(f"/api/temuan/{t}/terima").status_code == 403
    assert c.post(f"/api/temuan/{t}/kembalikan", json={"alasan": "tidak boleh"}).status_code == 403

    login(c, "tw")
    r = c.post(f"/api/temuan/{t}/terima")
    assert r.status_code == 422 and "evidence" in r.json()["detail"]["pesan"]
    assert c.post(f"/api/temuan/{t}/kembalikan", json={"alasan": "  "}).status_code == 422
    r = c.post(f"/api/temuan/{t}/kembalikan", json={"alasan": "Tolong lampirkan evidence."}).json()
    assert r["status"] == "perlu_perbaikan" and r["komentar"][0]["penulis"] == "Demo Technical Writer"
    assert c.post(f"/api/temuan/{t}/evidence", files={"file": ("a.png", PNG)}).status_code == 403

    login(c, "redteam")
    assert tambah_evidence(c, t).status_code == 201
    kirim(c, t)
    login(c, "tw")
    assert c.post(f"/api/temuan/{t}/terima").json()["status"] == "diterima"


def test_tw_bisa_menerima_yang_salah_dikembalikan_ai(klien_http, monkeypatch):
    t = buat_temuan(klien_http, proyek_berjalan(klien_http))["id"]
    pasang_llm(monkeypatch, [("minta_perbaikan", {"alasan": "Alasan AI yang keliru"})])
    assert kirim(klien_http, t)["temuan"]["status"] == "perlu_perbaikan"
    login(klien_http, "tw")
    assert klien_http.post(f"/api/temuan/{t}/terima").json()["status"] == "diterima"


@pytest.mark.parametrize(
    "nama,isi,status",
    [
        ("a.PNG", PNG, 201), ("a.jpg", b"\xff\xd8\xff\xe0x", 201), ("a.pdf", b"%PDF-1.7", 201), ("a.txt", "HTTP/1.1 200 ✓".encode(), 201),
        ("a.html", b"<script>", 422), ("a.svg", b"<svg/>", 422), ("a.png.exe", PNG, 422), ("a.png", b"<html>", 422),
        ("a.txt", b"\x00\x01", 422), ("a.png", b"", 422), ("tanpa", PNG, 422),
        ("a.png", PNG + b"x" * (5 * 1024 * 1024 - len(PNG)), 201), ("a.png", PNG + b"x" * (5 * 1024 * 1024), 413),
    ],
)
def test_batas_evidence(klien_http, nama, isi, status):
    t = buat_temuan(klien_http, proyek_berjalan(klien_http), evidence=False)["id"]
    assert tambah_evidence(klien_http, t, nama, isi).status_code == status


def test_jumlah_dan_nama_evidence(klien_http, tmp_path):
    t = buat_temuan(klien_http, proyek_berjalan(klien_http), evidence=False)["id"]
    for _ in range(10):
        r = tambah_evidence(klien_http, t, "../../../luar.png")
        assert r.status_code == 201
    assert tambah_evidence(klien_http, t).status_code == 422
    assert r.json()["evidence"][0]["nama_file"] == "luar.png"
    assert len(list((tmp_path / "uploads").iterdir())) == 10


def test_akses_temuan_dan_evidence(klien_http):
    c = klien_http
    proyek_id = proyek_berjalan(c)
    t = buat_temuan(c, proyek_id)
    url = f"/api/evidence/{t['evidence'][0]['id']}"
    r = c.get(url)
    assert r.status_code == 200 and r.content == PNG
    assert r.headers["content-disposition"].startswith("attachment") and r.headers["x-content-type-options"] == "nosniff"
    login(c, "tw")
    assert c.get(url).status_code == 200
    login(c, "pm")
    assert c.get(url).status_code == 200  # PM melihat semua proyek (docs/02)
    tim(c, proyek_id)  # kosongkan tim
    for peran in ("redteam", "tw"):
        login(c, peran)
        assert c.get(url).status_code == 404
        assert c.get(f"/api/proyek/{proyek_id}/temuan").status_code == 404
    c.post("/api/logout")
    assert c.get(url).status_code == 401
