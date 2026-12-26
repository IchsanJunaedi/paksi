import copy

import pytest
from bantuan import CONTOH, DRAF, ITEMS, buat_proyek, login, pasang_llm, upload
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


def tim(c, proyek_id, *peran):
    calon = c.get(f"/api/proyek/{proyek_id}").json()["calon_anggota"]
    r = c.post(f"/api/proyek/{proyek_id}/anggota", json={"pengguna_ids": [p["id"] for p in calon if p["peran"] in peran]})
    assert r.status_code == 200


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


def test_versi_baru_peringatan_dan_cek_ulang_temuan(klien_http, conn, monkeypatch):
    proyek_id, v1 = siapkan(klien_http, monkeypatch)
    tim(klien_http, proyek_id, "redteam")
    assert setujui(klien_http, v1["id"]).status_code == 200
    # Endpoint temuan baru ada di tahap 3, jadi datanya dimasukkan langsung.
    ids = {}
    for target, status in [("https://shop.contoh.test/a", "diterima"), ("https://api.contoh.test/b", "diterima"), ("https://api.contoh.test/c", "draft")]:
        ids[target[-1]] = conn.execute(
            "INSERT INTO temuan (proyek_id, judul, target, status, dibuat_oleh) VALUES (%s, 'x', %s, %s, 2) RETURNING id",
            (proyek_id, target, status)).fetchone()["id"]
    conn.commit()

    baru = [i for i in ITEMS if "api" not in i["nilai"]]
    r = klien_http.put(f"/api/scope/{v1['id']}", json={"method": "grey_box", "deadline": "2027-01-20", "items": baru}).json()
    v2 = r["scope_menunggu"]
    assert (v2["nomor_versi"], r["scope_berlaku"]["id"], r["status"]) == (2, v1["id"], "berjalan")
    assert klien_http.put(f"/api/scope/{v1['id']}", json={"items": baru}).status_code == 409

    login(klien_http, "redteam")
    detail = klien_http.get(f"/api/proyek/{proyek_id}").json()
    assert detail["ada_scope_menunggu"] and detail["scope_berlaku"]["items"] == ITEMS

    login(klien_http, "pm")
    r = setujui(klien_http, v2["id"]).json()
    assert r["scope_berlaku"]["id"] == v2["id"] and not r["ada_scope_menunggu"]
    hasil = {b["id"]: (b["di_luar_scope"], b["status"]) for b in conn.execute("SELECT * FROM temuan WHERE proyek_id = %s", (proyek_id,))}
    assert hasil == {ids["a"]: (False, "diterima"), ids["b"]: (True, "perlu_perbaikan"), ids["c"]: (True, "draft")}
