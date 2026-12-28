import pytest
from bantuan import buat_proyek, buat_temuan, login, pasang_llm, proyek_berjalan, tim, upload
from test_laporan import generate, pdf, siap

from app.contoh import isi_contoh
from app.db import buka_koneksi
from app.kuota import KuotaHabis, pakai_satu, terpakai


@pytest.fixture
def kuota(conn, monkeypatch):
    def atur(batas):
        conn.execute("DELETE FROM pemakaian_ai")
        conn.commit()
        monkeypatch.setenv("AI_BATAS_HARIAN", str(batas))

    return atur


def test_batas_harian_menghentikan_ai_tapi_kerja_tetap_jalan(klien_http, conn, monkeypatch, kuota):
    c = klien_http
    proyek_id = proyek_berjalan(c)
    t = buat_temuan(c, proyek_id)["id"]
    kuota(2)
    palsu = pasang_llm(monkeypatch, *[[("baca_temuan", {})]] * 8)
    r = c.post(f"/api/temuan/{t}/kirim").json()
    assert len(palsu.permintaan) == 2 and terpakai(conn) == 2
    assert not r["ai_selesai"] and "Batas panggilan AI" in r["ai_pesan"] and r["temuan"]["status"] == "dikirim"
    login(c, "tw")
    assert c.post(f"/api/temuan/{t}/terima").json()["status"] == "diterima"
    r = generate(c, proyek_id).json()
    assert "Batas panggilan AI" in r["ai_pesan"] and r["laporan"][0]["status"] == "draf"
    assert generate(c, proyek_id, pakai_ai=False).json()["ai_pesan"] is None
    r = upload(c, buat_proyek(c)).json()
    assert not r["ai_berhasil"] and "Batas panggilan AI" in r["ai_pesan"]
    assert len(palsu.permintaan) == 2


def test_batas_nol_dan_hari_baru(conn, kuota):
    kuota(0)
    with pytest.raises(KuotaHabis):
        pakai_satu(conn)
    kuota(1)
    conn.execute("INSERT INTO pemakaian_ai VALUES (current_date - 5, 999)")
    pakai_satu(conn)  # pemakaian hari lain tidak ikut dihitung
    with pytest.raises(KuotaHabis):
        pakai_satu(conn)


def test_batas_tidak_terlewati_saat_bersamaan(conn, kuota):
    from concurrent.futures import ThreadPoolExecutor

    kuota(5)

    def coba(_):
        with buka_koneksi() as k:
            try:
                pakai_satu(k)
                return 1
            except KuotaHabis:
                return 0

    with ThreadPoolExecutor(12) as ex:
        assert sum(ex.map(coba, range(30))) == 5
    assert terpakai(conn) == 5


def test_masuk_cepat_hanya_di_mode_demo(klien_http, monkeypatch):
    c = klien_http
    assert c.get("/api/demo").json() == {"aktif": False}
    assert c.post("/api/login-demo", json={"peran": "pm"}).status_code == 404
    assert c.get("/api/saya").status_code == 401
    monkeypatch.setenv("MODE_DEMO", "true")
    assert c.get("/api/demo").json() == {"aktif": True}
    for peran in ("pm", "redteam", "tw"):
        assert c.post("/api/login-demo", json={"peran": peran}).json()["peran"] == peran
        assert c.get("/api/saya").json()["peran"] == peran
    assert c.post("/api/login-demo", json={"peran": "admin"}).status_code == 422


def test_audit_membedakan_ai_dan_manusia(klien_http, monkeypatch):
    c = klien_http
    proyek_id = proyek_berjalan(c)
    t = buat_temuan(c, proyek_id)["id"]
    pasang_llm(monkeypatch, [("cari_temuan_mirip", {})], [("terima_temuan", {})])
    c.post(f"/api/temuan/{t}/kirim")
    for peran in ("redteam", "tw"):
        login(c, peran)
        assert c.get("/api/audit").status_code == 403
    login(c, "pm")
    url = f"/api/audit?proyek_id={proyek_id}"
    ai, manusia = (c.get(f"{url}&aktor={a}").json()["baris"] for a in ("ai", "manusia"))
    assert [b["aksi"] for b in ai] == ["tool:terima_temuan", "tool:cari_temuan_mirip"]
    assert all(b["nama"] is None for b in ai) and all(b["nama"] and b["peran"] for b in manusia)
    assert {"kirim_temuan", "setujui_scope", "buat_proyek"} <= {b["aksi"] for b in manusia}
    semua = c.get(url).json()["baris"]
    assert len(semua) == len(ai) + len(manusia) and {b["proyek_id"] for b in semua} == {proyek_id}
    assert c.get("/api/audit?aktor=robot").status_code == 422


def test_audit_per_halaman(klien_http, conn):
    conn.execute("INSERT INTO audit_log (aktor, aksi, objek) SELECT 'ai', 'x', 'proyek:0' FROM generate_series(1, 60)")
    conn.commit()
    login(klien_http, "pm")
    satu = klien_http.get("/api/audit").json()
    dua = klien_http.get(f"/api/audit?sebelum={satu['baris'][-1]['id']}").json()
    assert satu["ada_lagi"] and len(satu["baris"]) == 50
    assert dua["baris"][0]["id"] < satu["baris"][-1]["id"]


def test_angka_dashboard(klien_http):
    from datetime import timedelta

    from app.kuota import hari_ini

    c = klien_http
    proyek_id, _ = siap(c)
    lewat = buat_proyek(c, deadline=str(hari_ini() - timedelta(days=3)))
    daftar = {p["id"]: p for p in c.get("/api/proyek").json()}
    assert daftar[lewat]["sisa_hari"] == -3 and daftar[lewat]["status_laporan"] is None
    p = daftar[proyek_id]
    assert (p["temuan_total"], p["temuan_diterima"], p["temuan_dikirim"], p["scope_menunggu"]) == (1, 1, 0, False)


@pytest.mark.parametrize(
    "isi,pesan",
    [
        ({"klien_id": 1, "nama": " ", "method": "grey_box", "deadline": "2027-01-01"}, "Kolom nama wajib diisi."),
        ({"klien_id": 1, "nama": "a", "method": "x", "deadline": "2027-99-01"}, "Isi kolom metode tidak sah. Tanggal pada kolom deadline tidak sah."),
        ({}, "Kolom klien wajib diisi. Kolom nama wajib diisi. Kolom metode wajib diisi. Kolom deadline wajib diisi."),
    ],
)
def test_pesan_validasi_bahasa_indonesia(klien_http, isi, pesan):
    login(klien_http, "pm")
    r = klien_http.post("/api/proyek", json=isi)
    assert r.status_code == 422 and r.json()["detail"] == pesan


def test_data_contoh(klien_http, conn, monkeypatch):
    """Database kosong diisi sekali, mengikuti aturan yang sama dengan data biasa."""
    c = klien_http
    conn.execute(
        """TRUNCATE klien, proyek, anggota_proyek, scope_versi, scope_item, temuan, evidence, komentar, laporan,
           laporan_temuan, retest, audit_log RESTART IDENTITY"""
    )
    conn.commit()
    palsu = pasang_llm(monkeypatch)
    assert isi_contoh(conn) is True
    assert isi_contoh(conn) is False
    conn.commit()
    assert palsu.permintaan == []

    login(c, "pm")
    daftar = c.get("/api/proyek").json()
    assert {p["status"] for p in daftar} == {"draft", "menunggu_scope", "berjalan", "review_laporan", "selesai"}
    assert daftar[-1]["status"] == "selesai"
    salah = conn.execute(
        """SELECT count(*) AS n FROM temuan t WHERE status = 'diterima'
           AND NOT EXISTS (SELECT 1 FROM evidence e WHERE e.temuan_id = t.id)"""
    ).fetchone()["n"]
    assert salah == 0
    log = conn.execute("SELECT detail FROM audit_log WHERE aksi NOT LIKE 'login%'").fetchall()
    assert log and all(b["detail"].get("contoh") for b in log)
    for b in conn.execute("SELECT nilai FROM scope_item WHERE tipe = 'url'"):
        assert b["nilai"].endswith(".contoh.test")

    menunggu, selesai = (next(p["id"] for p in daftar if p["status"] == s) for s in ("review_laporan", "selesai"))
    teks, baca = pdf(c, c.get(f"/api/proyek/{selesai}/laporan").json()[0]["id"])
    assert "Klinik Contoh Sehat" in teks and "Laporan Final" in teks and "Closed" in teks
    assert sum(len(h.images) for h in baca.pages) == 5  # grafik, dua bukti awal, dua bukti retest
    l = c.get(f"/api/proyek/{menunggu}/laporan").json()[0]
    assert l["masalah"] == [] and c.post(f"/api/laporan/{l['id']}/setujui").status_code == 200
