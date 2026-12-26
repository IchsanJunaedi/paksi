import io

import docx
from bantuan import buat_temuan, login, tambah_evidence
from docx.enum.text import WD_COLOR_INDEX
from test_laporan import generate, isi_penuh, pdf, png, siap


def unduh(c, laporan_id):
    r = c.get(f"/api/laporan/{laporan_id}/docx")
    assert r.status_code == 200, r.text
    return r, docx.Document(io.BytesIO(r.content))


def semua_run(d):
    yield from (r for p in d.paragraphs for r in p.runs)
    yield from (r for t in d.tables for b in t.rows for s in b.cells for p in s.paragraphs for r in p.runs)


def teks(d):
    return " ".join(" ".join(r.text for r in semua_run(d)).split())


def test_docx_draf_berisi_data_redteam_dan_menandai_bagian_tw(klien_http, conn):
    c = klien_http
    proyek_id, (temuan_id,) = siap(c, {"judul": "XSS | di **ulasan**", "langkah": "1. Buka <b>.\n2. Kirim\x07 ulasan."})
    l = generate(c, proyek_id, pakai_ai=False).json()["laporan"][0]
    r, d = unduh(c, l["id"])
    assert r.headers["content-disposition"].endswith('-v1-draf.docx"')
    isi = teks(d)
    for ada in ("XSS | di **ulasan**", "1. Buka <b>.", "DRAF, belum disetujui PM", "Gambar 1.1. Alert muncul"):
        assert ada in isi, ada
    assert len(d.inline_shapes) == 2  # grafik severity dan satu evidence
    judul = [p.text for p in d.paragraphs if p.style.name.startswith("Heading")]
    assert judul == [
        "DETAIL DOKUMEN", "OTORITAS DOKUMEN", "VERSI DOKUMEN", "TIM PENGUJI", "1. RINGKASAN EKSEKUTIF",
        "1.1 Ruang Lingkup Pekerjaan", "1.2 Lokasi dan Jadwal Pekerjaan", "1.3 Penilaian Tingkat Risiko",
        "1.4 Standar dan Acuan", "1.5 Ringkasan Temuan", "2. DETAIL TEKNIS TEMUAN", "2.1 Detail Temuan",
        "2.1.1 XSS | di **ulasan**", "Deskripsi", "Endpoint Terdampak", "Narasi Pengujian", "Dampak", "Rekomendasi",
        "Referensi", "Verifikasi", "3. REKOMENDASI", "4. KESIMPULAN",
    ]  # fmt: skip
    assert [p.text for p in d.paragraphs][3] == "DAFTAR ISI" and isi.count("4. KESIMPULAN") == 2
    # Semua penanda kosong distabilo, dan hanya itu yang distabilo.
    kuning = [x.text for x in semua_run(d) if x.font.highlight_color == WD_COLOR_INDEX.YELLOW]
    assert len(kuning) == l["isi_markdown"].count("[Diisi Technical Writer:") > 0
    assert all(k.startswith("[Diisi Technical Writer:") and k.endswith("]") for k in kuning)
    assert conn.execute("SELECT count(*) AS n FROM audit_log WHERE aksi = 'unduh_docx'").fetchone()["n"] == 1


def test_docx_disetujui_memuat_isi_yang_sama_dengan_pdf(klien_http):
    c = klien_http
    proyek_id, _ = siap(c)
    l = isi_penuh(c, generate(c, proyek_id, pakai_ai=False).json()["laporan"][0])
    c.post(f"/api/laporan/{l['id']}/ajukan")
    login(c, "pm")
    assert c.post(f"/api/laporan/{l['id']}/setujui").status_code == 200
    isi_pdf, _ = pdf(c, l["id"])
    login(c, "tw")
    r, d = unduh(c, l["id"])
    assert "draf" not in r.headers["content-disposition"]
    isi = teks(d)
    assert "OTORITAS DOKUMEN" in isi and "Diisi manual oleh TW." in isi and "belum disetujui" not in isi
    kurang = {k for k in isi.replace("•", "").split() if k not in isi_pdf and len(k) < 20}
    assert kurang <= {"Halaman"}, kurang


def test_docx_tidak_membuka_evidence_proyek_lain(klien_http):
    c = klien_http
    siap(c)
    lain = c.get("/api/proyek").json()[0]["id"]
    asing = c.get(f"/api/proyek/{lain}/temuan").json()[0]["evidence"][0]["id"]
    proyek_id, _ = siap(c)
    l = generate(c, proyek_id, pakai_ai=False).json()["laporan"][0]
    c.put(f"/api/laporan/{l['id']}", json={"isi_markdown": f"![curian](evidence:{asing})"})
    _, d = unduh(c, l["id"])
    assert len(d.inline_shapes) == 0 and "[Gambar curian tidak bisa ditampilkan]" in teks(d)


def test_temuan_yang_dikirim_setelah_draf_muncul_di_antrean_tw(klien_http):
    c = klien_http
    proyek_id, _ = siap(c)
    hitung = lambda: next(p["temuan_belum_dilaporkan"] for p in c.get("/api/proyek").json() if p["id"] == proyek_id)  # noqa: E731
    assert hitung() == 1
    generate(c, proyek_id, pakai_ai=False)
    assert hitung() == 0
    login(c, "redteam")
    t = buat_temuan(c, proyek_id, evidence=False, judul="Temuan susulan")["id"]
    tambah_evidence(c, t, "bukti.png", png(), "Bukti susulan")
    c.post(f"/api/temuan/{t}/kirim")
    login(c, "tw")
    assert hitung() == 1  # tanpa menunggu diterima
