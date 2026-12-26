import copy

import pytest
from bantuan import (
    CONTOH,
    DRAF,
    ITEMS,
    TEMUAN,
    buat_proyek,
    buat_temuan,
    login,
    pasang_llm,
    proyek_berjalan,
    tim,
    upload,
)
from openai import APIConnectionError
import httpx2

SIMPAN = ("simpan_scope_draf", DRAF)


def siapkan(c, monkeypatch, **proyek):
    """Proyek dengan scope contoh yang sudah dibaca (LLM palsu), belum disetujui."""
    proyek_id = buat_proyek(c, **proyek)
    pasang_llm(monkeypatch, [SIMPAN])
    r = upload(c, proyek_id)
    assert r.status_code == 201 and r.json()["ai_berhasil"]
    return proyek_id, r.json()["proyek"]["scope_menunggu"]


def setujui(c, scope_id, **pilihan):
    return c.post(f"/api/scope/{scope_id}/setujui", json=pilihan)


def test_upload_mengisi_draf_dan_audit(klien_http, conn, monkeypatch):
    proyek_id, scope = siapkan(klien_http, monkeypatch)
    assert scope["items"] == ITEMS
    assert (scope["method"], scope["deadline"], scope["info_kurang"]) == ("grey_box", "2027-01-20", [])
    assert klien_http.get(f"/api/proyek/{proyek_id}").json()["status"] == "menunggu_scope"
    log = conn.execute("SELECT aktor, aksi FROM audit_log WHERE objek = %s ORDER BY id", (f"scope_versi:{scope['id']}",)).fetchall()
    assert [b["aksi"] for b in log] == ["upload_scope", "tool:simpan_scope_draf"]
    assert log[1]["aktor"] == "ai"


def test_deadline_karangan_ditolak_lalu_ditandai_kosong(klien_http, monkeypatch):
    isi = CONTOH.replace("Deadline laporan: 20 Januari 2027\n", "")
    karangan = DRAF
    dari_periode = {**DRAF, "deadline": "2027-01-16", "deadline_kutipan": DRAF["periode_kutipan"]}
    benar = {**DRAF, "deadline": None, "deadline_kutipan": None}
    proyek_id = buat_proyek(klien_http)
    palsu = pasang_llm(monkeypatch, *[[("simpan_scope_draf", d)] for d in (karangan, dari_periode, benar)])
    scope = upload(klien_http, proyek_id, isi).json()["proyek"]["scope_menunggu"]
    assert scope["deadline"] is None
    assert [k["bidang"] for k in scope["info_kurang"]] == ["deadline"]
    assert "deadline_kutipan" in palsu.permintaan[1][-1]["content"]
    assert "bukan deadline" in palsu.permintaan[2][-1]["content"]


def test_target_karangan_ditolak(klien_http, monkeypatch):
    draf = copy.deepcopy(DRAF)
    draf["items"].append({"jenis": "in_scope", "tipe": "domain", "nilai": "karangan.test"})
    proyek_id = buat_proyek(klien_http)
    pasang_llm(monkeypatch, [("simpan_scope_draf", draf)])
    r = upload(klien_http, proyek_id).json()
    assert r["ai_berhasil"] is False and r["proyek"]["scope_menunggu"]["items"] == []


def test_maksimal_delapan_langkah_dan_tool_tak_dikenal(klien_http, conn, monkeypatch):
    proyek_id = buat_proyek(klien_http)
    palsu = pasang_llm(monkeypatch, *[[("setujui_scope", {})] * 3 for _ in range(10)])
    scope = upload(klien_http, proyek_id).json()["proyek"]["scope_menunggu"]
    assert scope["disetujui_pada"] is None
    n = conn.execute("SELECT count(*) AS n FROM audit_log WHERE aktor = 'ai' AND objek = %s", (f"scope_versi:{scope['id']}",)).fetchone()["n"]
    assert n == 8 and len(palsu.permintaan) == 3


def test_api_mati_tetap_bisa_manual(klien_http, monkeypatch):
    proyek_id = buat_proyek(klien_http)

    def mati():
        raise APIConnectionError(request=httpx2.Request("POST", "https://contoh.test"))

    monkeypatch.setattr("app.agen.klien_llm", mati)
    r = upload(klien_http, proyek_id)
    assert r.status_code == 201 and r.json()["ai_berhasil"] is False
    scope = r.json()["proyek"]["scope_menunggu"]
    assert len(scope["info_kurang"]) == 5
    assert setujui(klien_http, scope["id"]).status_code == 422  # belum ada target
    r = klien_http.put(f"/api/scope/{scope['id']}", json={"method": "grey_box", "items": ITEMS})
    assert [k["bidang"] for k in r.json()["scope_menunggu"]["info_kurang"]] == ["periode", "deadline"]
    r = setujui(klien_http, scope["id"])
    assert r.status_code == 200
    assert (r.json()["status"], r.json()["deadline"]) == ("berjalan", "2027-01-20")


@pytest.mark.parametrize("nama,isi,status", [("a.txt", "x", 422), ("a.md", "", 422), ("a.md", b"\xff\xfe", 422), ("a.md", "x" * 100_001, 413)])
def test_file_tidak_sah(klien_http, nama, isi, status):
    assert upload(klien_http, buat_proyek(klien_http), isi, nama).status_code == status


@pytest.mark.parametrize("dari,method,deadline", [("scope", "grey_box", "2027-01-20"), ("proyek", "black_box", "2027-02-01")])
def test_pm_memilih_nilai_saat_berbeda(klien_http, monkeypatch, dari, method, deadline):
    _, scope = siapkan(klien_http, monkeypatch, method="black_box", deadline="2027-02-01")
    assert setujui(klien_http, scope["id"]).status_code == 422
    assert setujui(klien_http, scope["id"], method_dari=dari).status_code == 422
    r = setujui(klien_http, scope["id"], method_dari=dari, deadline_dari=dari)
    assert (r.json()["method"], r.json()["deadline"]) == (method, deadline)
    assert setujui(klien_http, scope["id"]).status_code == 409


def test_hanya_pm(klien_http, monkeypatch):
    proyek_id, scope = siapkan(klien_http, monkeypatch)
    for peran in ("redteam", "tw"):
        tim(klien_http, proyek_id, "redteam", "tw")
        login(klien_http, peran)
        assert setujui(klien_http, scope["id"]).status_code == 403
        assert klien_http.put(f"/api/scope/{scope['id']}", json={"items": []}).status_code == 403
        assert upload(klien_http, proyek_id).status_code == 403
        assert klien_http.post(f"/api/proyek/{proyek_id}/anggota", json={"pengguna_ids": []}).status_code == 403
        assert klien_http.get("/api/klien").status_code == 403
        login(klien_http, "pm")


def test_redteam_hanya_melihat_proyeknya(klien_http, monkeypatch):
    proyek_id, _ = siapkan(klien_http, monkeypatch)
    login(klien_http, "redteam")
    assert klien_http.get(f"/api/proyek/{proyek_id}").status_code == 404
    assert proyek_id not in [p["id"] for p in klien_http.get("/api/proyek").json()]
    login(klien_http, "pm")
    tim(klien_http, proyek_id, "redteam")
    login(klien_http, "redteam")
    detail = klien_http.get(f"/api/proyek/{proyek_id}").json()
    assert detail["scope_berlaku"] is None and detail["ada_scope_menunggu"]
    assert "scope_menunggu" not in detail and "calon_anggota" not in detail


def test_pm_tidak_bisa_jadi_anggota(klien_http):
    proyek_id = buat_proyek(klien_http)
    saya = klien_http.get("/api/saya").json()["id"]
    assert klien_http.post(f"/api/proyek/{proyek_id}/anggota", json={"pengguna_ids": [saya]}).status_code == 422


def test_versi_baru_peringatan_dan_cek_ulang_temuan(klien_http):
    """Seluruhnya lewat API: temuan diterima, scope berubah, temuan ditandai, diperbaiki, lalu diterima lagi."""
    c = klien_http
    proyek_id = proyek_berjalan(c)
    a = buat_temuan(c, proyek_id)["id"]
    b = buat_temuan(c, proyek_id, judul="IDOR pesanan", target="https://api.contoh.test/pesanan")["id"]
    k = buat_temuan(c, proyek_id, judul="CORS longgar", target="https://api.contoh.test/kirim")["id"]
    d = buat_temuan(c, proyek_id, judul="Draft", target="https://api.contoh.test/x")["id"]
    for t in (a, b, k):
        assert c.post(f"/api/temuan/{t}/kirim").json()["temuan"]["status"] == "dikirim"
    login(c, "tw")
    for t in (a, b):
        assert c.post(f"/api/temuan/{t}/terima").json()["status"] == "diterima"

    login(c, "pm")
    v1 = c.get(f"/api/proyek/{proyek_id}").json()["scope_berlaku"]
    baru = [i for i in ITEMS if "api" not in i["nilai"]]
    isi = {"method": "grey_box", "deadline": "2027-01-20", "items": baru}
    r = c.put(f"/api/scope/{v1['id']}", json=isi).json()
    v2 = r["scope_menunggu"]
    assert (v2["nomor_versi"], r["scope_berlaku"]["id"], r["status"]) == (2, v1["id"], "berjalan")
    assert c.put(f"/api/scope/{v1['id']}", json=isi).status_code == 409

    # Selama menunggu: peringatan muncul, versi lama tetap dipakai, temuan tidak berubah.
    login(c, "redteam")
    detail = c.get(f"/api/proyek/{proyek_id}").json()
    assert detail["ada_scope_menunggu"] and detail["scope_berlaku"]["items"] == ITEMS
    assert not any(t["di_luar_scope"] for t in c.get(f"/api/proyek/{proyek_id}/temuan").json())
    buat_temuan(c, proyek_id, judul="Masih boleh", target="https://api.contoh.test/y")

    login(c, "pm")
    assert not setujui(c, v2["id"]).json()["ada_scope_menunggu"]
    login(c, "redteam")
    hasil = {t["id"]: t for t in c.get(f"/api/proyek/{proyek_id}/temuan").json()}
    assert {i: (hasil[i]["di_luar_scope"], hasil[i]["status"]) for i in (a, b, k, d)} == {
        a: (False, "diterima"),
        b: (True, "perlu_perbaikan"),
        k: (True, "perlu_perbaikan"),
        d: (True, "draft"),
    }
    assert hasil[b]["penolakan_scope"]["scope_versi"] == 2 and hasil[a]["penolakan_scope"] is None

    # Yang ditandai tidak bisa dikirim atau diterima sebelum targetnya diperbaiki.
    assert c.post(f"/api/temuan/{b}/kirim").status_code == 422
    login(c, "tw")
    assert c.post(f"/api/temuan/{b}/terima").status_code == 422
    login(c, "redteam")
    r = c.put(f"/api/temuan/{b}", json={**TEMUAN, "judul": "IDOR pesanan", "target": "https://shop.contoh.test/pesanan"})
    assert r.json()["di_luar_scope"] is False
    assert c.post(f"/api/temuan/{b}/kirim").status_code == 200
    login(c, "tw")
    assert c.post(f"/api/temuan/{b}/terima").json()["status"] == "diterima"
