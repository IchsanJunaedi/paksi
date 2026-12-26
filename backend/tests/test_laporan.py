import io
import re

import pytest
from bantuan import DRAF, ITEMS, TEMUAN, buat_temuan, login, pasang_llm, proyek_berjalan, tambah_evidence, tim
from PIL import Image
from pypdf import PdfReader


def png(warna="red"):
    data = io.BytesIO()
    Image.new("RGB", (400, 200), warna).save(data, "PNG")
    return data.getvalue()


def siap(c, *ubahan):
    """Proyek dengan temuan yang diterima TW secara manual. Berakhir login tw."""
    proyek_id, ids = proyek_berjalan(c), []
    for ubah in ubahan or ({},):
        t = buat_temuan(c, proyek_id, evidence=False, **ubah)["id"]
        assert tambah_evidence(c, t, "bukti.png", png(), "Alert muncul").status_code == 201
        c.post(f"/api/temuan/{t}/kirim")
        ids.append(t)
    login(c, "tw")
    for t in c.get(f"/api/proyek/{proyek_id}/temuan").json():
        if t["status"] != "diterima":  # dengan model asli, AI bisa sudah menerimanya
            assert c.post(f"/api/temuan/{t['id']}/terima").json()["status"] == "diterima"
    return proyek_id, ids


def narasi(ids, **ubah):
    return {
        "ringkasan_eksekutif": "Pengujian toko online menemukan kelemahan yang perlu segera diperbaiki.",
        "rekomendasi": [
            {"temuan_id": i, "tindakan": [f"Terapkan output encoding nomor {i}."], "tindakan_singkat": "Terapkan encoding."}
            for i in ids
        ],
        "kesimpulan": "Perbaiki temuan ini lalu lakukan retest.",
        **ubah,
    }


def generate(c, proyek_id, **isi):
    return c.post(f"/api/proyek/{proyek_id}/laporan/generate", json=isi)


def isi_penuh(c, l):
    """Ganti penanda kosong seperti yang dilakukan TW saat AI mati."""
    teks = re.sub(r"\[Diisi Technical Writer:[^\]]*\]", "Diisi manual oleh TW.", l["isi_markdown"])
    r = c.put(f"/api/laporan/{l['id']}", json={"isi_markdown": teks})
    assert r.status_code == 200
    return r.json()[0]


def pdf(c, laporan_id):
    r = c.get(f"/api/laporan/{laporan_id}/pdf")
    assert r.status_code == 200, r.text
    baca = PdfReader(io.BytesIO(r.content))
    return " ".join(" ".join(h.extract_text() for h in baca.pages).split()), baca


def status_proyek(c, proyek_id):
    return c.get(f"/api/proyek/{proyek_id}").json()["status"]


def test_alur_penuh_dengan_ai(klien_http, monkeypatch):
    c = klien_http
    proyek_id, (low, high) = siap(c, {"severity": "low", "judul": "Sesi tidak berakhir"}, {})
    pasang_llm(monkeypatch, [("baca_proyek", {}), ("baca_temuan", {"temuan_ids": [low, high]})],
               [("simpan_draf_laporan", narasi([low, high]))])
    r = generate(c, proyek_id)
    assert r.status_code == 201 and r.json()["ai_berhasil"]
    l = r.json()["laporan"][0]
    assert (l["versi"], l["status"], l["masalah"]) == (1, "draf", [])
    assert f"5.1 {TEMUAN['judul']}" in l["isi_markdown"] and "5.2 Sesi tidak berakhir" in l["isi_markdown"]  # urut severity
    assert c.get(f"/api/laporan/{l['id']}/pdf").status_code == 409

    assert c.post(f"/api/laporan/{l['id']}/ajukan").json()[0]["status"] == "diajukan"
    assert status_proyek(c, proyek_id) == "review_laporan"
    assert c.put(f"/api/laporan/{l['id']}", json={"isi_markdown": "x"}).status_code == 409
    assert generate(c, proyek_id).status_code == 409
    assert c.get(f"/api/laporan/{l['id']}/pdf").status_code == 409

    login(c, "pm")
    assert c.post(f"/api/laporan/{l['id']}/kembalikan", json={"alasan": ""}).status_code == 422
    r = c.post(f"/api/laporan/{l['id']}/kembalikan", json={"alasan": "Ringkasan terlalu singkat."}).json()[0]
    assert (r["status"], r["alasan_kembali"]) == ("dikembalikan", "Ringkasan terlalu singkat.")
    assert status_proyek(c, proyek_id) == "berjalan"

    login(c, "tw")
    c.put(f"/api/laporan/{l['id']}", json={"isi_markdown": l["isi_markdown"].replace("segera", "sangat segera")})
    c.post(f"/api/laporan/{l['id']}/ajukan")
    login(c, "pm")
    assert c.post(f"/api/laporan/{l['id']}/setujui").json()[0]["status"] == "disetujui"
    assert status_proyek(c, proyek_id) == "selesai"

    teks, baca = pdf(c, l["id"])
    for potongan in ("LAPORAN PENGUJIAN KEAMANAN", "PT Toko Contoh Digital", "Laporan Pretest | Versi 1", "Demo Red Team",
                     "Demo Technical Writer", "Demo PM", "sangat segera", "https://payment.contoh.test", "7 hari",
                     "<script>alert(1)</script>", "Gambar 1.1. Alert muncul", f"encoding nomor {high}", "KESIMPULAN"):
        assert potongan in teks, potongan
    assert sum(len(h.images) for h in baca.pages) == 2

    # Versi yang disetujui terkunci; perbaikan menjadi versi baru dan proyek berjalan lagi.
    login(c, "tw")
    assert c.put(f"/api/laporan/{l['id']}", json={"isi_markdown": "x"}).status_code == 409
    baru = generate(c, proyek_id, pakai_ai=False).json()["laporan"]
    assert [x["versi"] for x in baru] == [2, 1] and status_proyek(c, proyek_id) == "berjalan"
    pdf(c, l["id"])  # versi lama tetap bisa diunduh


def test_ai_mati_diisi_manual(klien_http):
    c = klien_http
    proyek_id, _ = siap(c)
    r = generate(c, proyek_id).json()
    l = r["laporan"][0]
    assert not r["ai_berhasil"] and "belum diisi" in l["masalah"][0]
    assert c.post(f"/api/laporan/{l['id']}/ajukan").status_code == 422
    assert isi_penuh(c, l)["masalah"] == []
    assert c.post(f"/api/laporan/{l['id']}/ajukan").status_code == 200


def test_hak_akses(klien_http):
    c = klien_http
    proyek_id, _ = siap(c)
    l = isi_penuh(c, generate(c, proyek_id).json()["laporan"][0])
    for jenis in ("retest", "final"):
        r = generate(c, proyek_id, jenis=jenis)
        assert r.status_code == 422 and "belum tersedia" in r.json()["detail"]
    c.post(f"/api/laporan/{l['id']}/ajukan")
    for peran in ("tw", "redteam"):
        login(c, peran)
        assert c.post(f"/api/laporan/{l['id']}/setujui").status_code == 403
        assert c.post(f"/api/laporan/{l['id']}/kembalikan", json={"alasan": "coba-coba"}).status_code == 403
    assert c.get(f"/api/proyek/{proyek_id}/laporan").json() == []  # Red Team: hanya yang disetujui
    login(c, "pm")
    assert generate(c, proyek_id).status_code == 403
    assert c.post(f"/api/laporan/{l['id']}/setujui").status_code == 200
    tim(c, proyek_id)
    login(c, "redteam")
    assert c.get(f"/api/laporan/{l['id']}/pdf").status_code == 404
    assert c.get(f"/api/proyek/{proyek_id}/laporan").status_code == 404


def test_hanya_temuan_diterima(klien_http):
    c = klien_http
    proyek_id = proyek_berjalan(c)
    t = buat_temuan(c, proyek_id, judul="Belum diperiksa")["id"]
    c.post(f"/api/temuan/{t}/kirim")
    login(c, "tw")
    assert generate(c, proyek_id).status_code == 422
    login(c, "redteam")
    lain = buat_temuan(c, proyek_id, judul="Sudah diterima")["id"]
    c.post(f"/api/temuan/{lain}/kirim")
    login(c, "tw")
    c.post(f"/api/temuan/{lain}/terima")
    isi = generate(c, proyek_id).json()["laporan"][0]["isi_markdown"]
    assert "Sudah diterima" in isi and "Belum diperiksa" not in isi


@pytest.mark.parametrize("cara", ["ubah", "evidence", "kembalikan", "scope"])
def test_laporan_basi_tidak_bisa_diajukan_atau_disetujui(klien_http, cara):
    c = klien_http
    proyek_id, (t,) = siap(c)
    l = isi_penuh(c, generate(c, proyek_id).json()["laporan"][0])
    c.post(f"/api/laporan/{l['id']}/ajukan")

    if cara == "kembalikan":
        c.post(f"/api/temuan/{t}/kembalikan", json={"alasan": "Perlu dicek lagi."})
    elif cara == "scope":
        login(c, "pm")
        s = c.get(f"/api/proyek/{proyek_id}").json()["scope_berlaku"]["id"]
        isi = {k: v for k, v in DRAF.items() if not k.endswith("_kutipan")}
        v2 = c.put(f"/api/scope/{s}", json={**isi, "items": ITEMS[:-1]}).json()["scope_menunggu"]["id"]
        assert c.post(f"/api/scope/{v2}/setujui", json={}).status_code == 200
    else:
        login(c, "redteam")
        if cara == "ubah":
            c.put(f"/api/temuan/{t}", json={**TEMUAN, "severity": "low"})
        else:
            tambah_evidence(c, t, "b.png", png())
        c.post(f"/api/temuan/{t}/kirim")
        login(c, "tw")
        assert c.post(f"/api/temuan/{t}/terima").json()["status"] == "diterima"  # diterima lagi, tapi isinya lain

    login(c, "pm")
    r = c.post(f"/api/laporan/{l['id']}/setujui")
    assert r.status_code == 422 and "Generate ulang" in r.json()["detail"]
    c.post(f"/api/laporan/{l['id']}/kembalikan", json={"alasan": "Generate ulang."})
    login(c, "tw")
    assert c.post(f"/api/laporan/{l['id']}/ajukan").status_code == 422


def test_karangan_ai_ditolak(klien_http, monkeypatch):
    c = klien_http
    proyek_id, (t,) = siap(c)
    palsu = pasang_llm(
        monkeypatch,
        [("simpan_draf_laporan", narasi([]))],
        [("simpan_draf_laporan", narasi([t], ringkasan_eksekutif="Sebanyak 98765 pelanggan terdampak kelemahan ini."))],
        [("simpan_draf_laporan", narasi([t], kesimpulan="Lihat CVE-2020-9999 dan https://karangan.test/x untuk detail."))],
        [("simpan_draf_laporan", narasi([t], kesimpulan="Diuji 5 sampai 16 Januari 2027, dengan 1 temuan high."))],
    )
    assert generate(c, proyek_id).json()["ai_berhasil"]
    balasan = [p[-1]["content"] for p in palsu.permintaan[1:]]
    assert "tepat satu" in balasan[0] and "98765" in balasan[1]
    assert "CVE-2020-9999" in balasan[2] and "karangan.test" in balasan[2]


def test_ai_mengembalikan_temuan(klien_http, monkeypatch):
    c = klien_http
    proyek_id, (t,) = siap(c)
    pasang_llm(monkeypatch, [("minta_perbaikan", {"temuan_id": t, "alasan": "Langkah tidak bisa dipahami."})])
    r = generate(c, proyek_id).json()
    assert r["temuan_dikembalikan"] == t and r["laporan"] == []
    assert c.get(f"/api/proyek/{proyek_id}/temuan").json()[0]["status"] == "perlu_perbaikan"


def test_isi_temuan_tidak_bisa_merusak_susunan(klien_http):
    """Teks temuan yang menyerupai Markdown tetap tampil sebagai teks, dan evidence proyek lain tidak bisa disisipkan."""
    c = klien_http
    lain, (t_lain,) = siap(c)
    id_lain = c.get(f"/api/proyek/{lain}/temuan").json()[0]["evidence"][0]["id"]
    jahat = f"## 9. BAGIAN PALSU\n| a | b |\n![x](evidence:{id_lain})\n**tebal** C:\\temp\\* ' OR 1=1-- __x__ ✓"
    proyek_id, _ = siap(c, {"judul": "XSS | **q** pada\\", "deskripsi": jahat, "target": "https://shop.contoh.test/" + "a" * 270})
    l = generate(c, proyek_id).json()["laporan"][0]
    assert re.findall(r"(?m)^## .*", l["isi_markdown"])[-1] == "## 7. KESIMPULAN"
    assert not re.search(r"(?m)^## 9", l["isi_markdown"])
    # TW menulis langsung rujukan ke evidence proyek lain: tidak dibuka.
    l = isi_penuh(c, {**l, "isi_markdown": l["isi_markdown"] + f"\n![curian](evidence:{id_lain})"})
    c.post(f"/api/laporan/{l['id']}/ajukan")
    login(c, "pm")
    c.post(f"/api/laporan/{l['id']}/setujui")
    teks, baca = pdf(c, l["id"])
    for potongan in ("## 9. BAGIAN PALSU", "| a | b |", "**tebal** C:\\temp\\* ' OR 1=1-- __x__", "XSS | **q** pada\\"):
        assert potongan in teks, potongan
    assert "Gambar curian tidak bisa ditampilkan" in teks
    assert sum(len(h.images) for h in baca.pages) == 1
