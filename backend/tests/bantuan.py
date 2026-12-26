import json
from pathlib import Path
from types import SimpleNamespace

from conftest import PASSWORD_TES
from openai.types.chat import ChatCompletionMessage

CONTOH = (Path(__file__).resolve().parents[2] / "contoh" / "scope-contoh.md").read_text(encoding="utf-8")

ITEMS = [
    {"jenis": "in_scope", "tipe": "url", "nilai": "https://shop.contoh.test"},
    {"jenis": "in_scope", "tipe": "url", "nilai": "https://api.contoh.test"},
    {"jenis": "in_scope", "tipe": "ip", "nilai": "203.0.113.10"},
    {"jenis": "dilarang", "tipe": "url", "nilai": "https://payment.contoh.test"},
    {"jenis": "dilarang", "tipe": "aktivitas", "nilai": "Serangan denial of service"},
    {"jenis": "dilarang", "tipe": "aktivitas", "nilai": "Social engineering terhadap karyawan"},
]
DRAF = {
    "method": "grey_box", "method_kutipan": "Metode: grey box",
    "periode_mulai": "2027-01-05", "periode_selesai": "2027-01-16",
    "periode_kutipan": "Periode: 5 sampai 16 Januari 2027",
    "deadline": "2027-01-20", "deadline_kutipan": "Deadline laporan: 20 Januari 2027",
    "items": ITEMS,
}


def login(c, nama):
    r = c.post("/api/login", json={"email": f"{nama}@paksi.test", "password": PASSWORD_TES})
    assert r.status_code == 200
    return r.json()


def buat_proyek(c, method="grey_box", deadline="2027-01-20"):
    """Login sebagai PM lalu buat klien dan proyek."""
    login(c, "pm")
    klien = c.post("/api/klien", json={"nama": "PT Toko Contoh Digital"}).json()
    r = c.post("/api/proyek", json={"klien_id": klien["id"], "nama": "Toko", "method": method, "deadline": deadline})
    assert r.status_code == 201
    return r.json()["id"]


def upload(c, proyek_id, isi=CONTOH, nama="scope.md"):
    return c.post(f"/api/proyek/{proyek_id}/scope", files={"file": (nama, isi, "text/markdown")})


class LLMPalsu:
    """Memutar balasan yang sudah ditulis: tiap giliran berisi daftar (nama tool, argumen)."""

    def __init__(self, giliran):
        self.giliran, self.permintaan = list(giliran), []
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self._buat))

    def _buat(self, **kw):
        self.permintaan.append(json.loads(json.dumps(kw["messages"])))
        panggilan = self.giliran.pop(0) if self.giliran else []
        pesan = ChatCompletionMessage.model_validate({
            "role": "assistant", "content": "" if panggilan else "selesai",
            "tool_calls": [
                {"id": f"c{i}", "type": "function", "function": {"name": n, "arguments": json.dumps(a)}}
                for i, (n, a) in enumerate(panggilan)
            ] or None,
        })
        return SimpleNamespace(choices=[SimpleNamespace(message=pesan)])


def pasang_llm(monkeypatch, *giliran):
    palsu = LLMPalsu(giliran)
    monkeypatch.setattr("app.agen.klien_llm", lambda: palsu)
    return palsu


PNG = b"\x89PNG\r\n\x1a\n" + b"dummy"
TEMUAN = {
    "judul": "Stored XSS di kolom ulasan produk",
    "target": "https://shop.contoh.test/produk/ulasan",
    "deskripsi": "Isi ulasan ditampilkan tanpa encoding sehingga script tersimpan dan berjalan di browser pengunjung lain.",
    "langkah": "1. Login sebagai pembeli. 2. Buka halaman produk lalu tulis ulasan <script>alert(1)</script>. "
    "3. Buka halaman produk dari akun lain. 4. Kotak alert muncul.",
    "dampak": "Penyerang bisa menjalankan aksi atas nama pengunjung.",
    "severity": "high",
}


def tim(c, proyek_id, *peran):
    """Dijalankan sebagai PM."""
    calon = c.get(f"/api/proyek/{proyek_id}").json()["calon_anggota"]
    ids = [p["id"] for p in calon if p["peran"] in peran]
    assert c.post(f"/api/proyek/{proyek_id}/anggota", json={"pengguna_ids": ids}).status_code == 200


def proyek_berjalan(c):
    """Proyek dengan scope contoh yang sudah disetujui dan tim lengkap, semuanya lewat API. Berakhir login redteam."""
    proyek_id = buat_proyek(c)
    kosong = c.post(f"/api/proyek/{proyek_id}/scope", files={"file": ("s.md", "Scope diisi manual", "text/markdown")})
    scope_id = kosong.json()["proyek"]["scope_menunggu"]["id"]
    isi = {k: v for k, v in DRAF.items() if not k.endswith("_kutipan")}
    assert c.put(f"/api/scope/{scope_id}", json=isi).status_code == 200
    assert c.post(f"/api/scope/{scope_id}/setujui", json={}).status_code == 200
    tim(c, proyek_id, "redteam", "tw")
    login(c, "redteam")
    return proyek_id


def buat_temuan(c, proyek_id, evidence=True, **ubah):
    r = c.post(f"/api/proyek/{proyek_id}/temuan", json={**TEMUAN, **ubah})
    assert r.status_code == 201, r.text
    if evidence:
        r = tambah_evidence(c, r.json()["id"], keterangan="Tangkapan layar alert muncul di akun lain")
        assert r.status_code == 201, r.text
    return r.json()


def tambah_evidence(c, temuan_id, nama="bukti.png", isi=PNG, keterangan=""):
    return c.post(f"/api/temuan/{temuan_id}/evidence", files={"file": (nama, isi)}, data={"keterangan": keterangan})
