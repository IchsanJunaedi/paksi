from typing import Literal

import psycopg
from fastapi import APIRouter, HTTPException, UploadFile
from pydantic import BaseModel

from app.agen_scope import IsiScope, baca_scope_dengan_ai, simpan_isi
from app.db import catat_audit
from app.keamanan import Koneksi
from app.pencocokan import cek_target
from app.proyek import PM, ambil_proyek, ambil_scope, detail_proyek

router = APIRouter(prefix="/api")
MAKS_UKURAN = 100_000


class Persetujuan(BaseModel):
    """Wajib diisi hanya untuk bidang yang berbeda antara proyek dan scope."""

    method_dari: Literal["proyek", "scope"] | None = None
    deadline_dari: Literal["proyek", "scope"] | None = None


def _kunci_proyek(conn: psycopg.Connection, proyek_id: int) -> None:
    """Perubahan versi scope pada satu proyek berjalan bergantian."""
    conn.execute("SELECT 1 FROM proyek WHERE id = %s FOR UPDATE", (proyek_id,))


def _versi_baru(conn: psycopg.Connection, proyek_id: int, file_asli: str) -> int:
    versi_id = conn.execute(
        """INSERT INTO scope_versi (proyek_id, nomor_versi, file_asli)
           SELECT %s, coalesce(max(nomor_versi), 0) + 1, %s FROM scope_versi WHERE proyek_id = %s RETURNING id""",
        (proyek_id, file_asli, proyek_id),
    ).fetchone()["id"]
    simpan_isi(conn, versi_id, IsiScope(items=[]))
    return versi_id


def _ambil_versi_terkunci(conn: psycopg.Connection, scope_id: int, pm: dict) -> tuple[dict, dict]:
    """(proyek, versi). Hanya versi terbaru yang boleh diubah atau disetujui."""
    baris = conn.execute("SELECT proyek_id FROM scope_versi WHERE id = %s", (scope_id,)).fetchone()
    if baris is None:
        raise HTTPException(404, "Scope tidak ditemukan.")
    _kunci_proyek(conn, baris["proyek_id"])
    versi = ambil_scope(conn, baris["proyek_id"], False) or ambil_scope(conn, baris["proyek_id"], True)
    if versi["id"] != scope_id:
        raise HTTPException(409, "Ada versi scope yang lebih baru. Muat ulang halaman.")
    return ambil_proyek(conn, baris["proyek_id"], pm), versi


@router.post("/proyek/{proyek_id}/scope", status_code=201)
def upload_scope(proyek_id: int, file: UploadFile, conn: Koneksi, pm: PM):
    ambil_proyek(conn, proyek_id, pm)
    if not (file.filename or "").lower().endswith(".md"):
        raise HTTPException(422, "File scope harus berformat .md.")
    mentah = file.file.read(MAKS_UKURAN + 1)
    if len(mentah) > MAKS_UKURAN:
        raise HTTPException(413, "File scope maksimal 100 KB.")
    try:
        isi = mentah.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise HTTPException(422, "File scope harus teks UTF-8.") from None
    if not isi.strip() or "\x00" in isi:
        raise HTTPException(422, "File scope kosong atau bukan teks.")

    _kunci_proyek(conn, proyek_id)
    versi_id = _versi_baru(conn, proyek_id, isi)
    conn.execute("UPDATE proyek SET status = 'menunggu_scope' WHERE id = %s AND status = 'draft'", (proyek_id,))
    catat_audit(conn, f"pengguna:{pm['id']}", "upload_scope", f"scope_versi:{versi_id}", {"file": file.filename})
    conn.commit()  # simpan dan lepas kunci sebelum menunggu AI

    berhasil = baca_scope_dengan_ai(conn, versi_id, isi)
    return {"ai_berhasil": berhasil, "proyek": detail_proyek(proyek_id, conn, pm)}


@router.put("/scope/{scope_id}")
def ubah_scope(scope_id: int, data: IsiScope, conn: Koneksi, pm: PM):
    """Draf diubah di tempat. Versi yang sudah disetujui tidak berubah: dibuat versi baru."""
    proyek, versi = _ambil_versi_terkunci(conn, scope_id, pm)
    if versi["disetujui_pada"]:
        scope_id = _versi_baru(conn, proyek["id"], versi["file_asli"])
    simpan_isi(conn, scope_id, data)
    catat_audit(conn, f"pengguna:{pm['id']}", "ubah_scope", f"scope_versi:{scope_id}")
    return detail_proyek(proyek["id"], conn, pm)


def cek_ulang_temuan(conn: psycopg.Connection, proyek_id: int, items: list[dict]) -> list[int]:
    """Tandai temuan yang di luar scope baru. Yang sudah dikirim atau diterima kembali ke perlu_perbaikan."""
    di_luar = []
    for t in conn.execute("SELECT id, target FROM temuan WHERE proyek_id = %s", (proyek_id,)).fetchall():
        luar = not cek_target(t["target"], items)[0]
        conn.execute(
            """UPDATE temuan SET di_luar_scope = %(luar)s,
                   status = CASE WHEN %(luar)s AND status IN ('dikirim', 'diterima')
                                 THEN 'perlu_perbaikan' ELSE status END
               WHERE id = %(id)s""",
            {"luar": luar, "id": t["id"]},
        )
        if luar:
            di_luar.append(t["id"])
    return di_luar


@router.post("/scope/{scope_id}/setujui")
def setujui_scope(scope_id: int, data: Persetujuan, conn: Koneksi, pm: PM):
    proyek, versi = _ambil_versi_terkunci(conn, scope_id, pm)
    if versi["disetujui_pada"]:
        raise HTTPException(409, "Scope ini sudah disetujui.")
    if not any(i["jenis"] == "in_scope" for i in versi["items"]):
        raise HTTPException(422, "Isi minimal satu target in-scope sebelum menyetujui.")

    nilai = {}
    for bidang, pilihan in (("method", data.method_dari), ("deadline", data.deadline_dari)):
        nilai[bidang] = proyek[bidang]
        if versi[bidang] is not None and versi[bidang] != proyek[bidang]:
            if pilihan is None:
                raise HTTPException(422, f"Nilai {bidang} di proyek dan scope berbeda. Pilih salah satu.")
            if pilihan == "scope":
                nilai[bidang] = versi[bidang]

    conn.execute(
        """UPDATE proyek SET method = %s, deadline = %s,
               status = CASE WHEN status IN ('draft', 'menunggu_scope') THEN 'berjalan' ELSE status END
           WHERE id = %s""",
        (nilai["method"], nilai["deadline"], proyek["id"]),
    )
    conn.execute(
        "UPDATE scope_versi SET disetujui_oleh = %s, disetujui_pada = now() WHERE id = %s", (pm["id"], scope_id)
    )
    di_luar = cek_ulang_temuan(conn, proyek["id"], versi["items"])
    catat_audit(
        conn,
        f"pengguna:{pm['id']}",
        "setujui_scope",
        f"scope_versi:{scope_id}",
        {"method": nilai["method"], "deadline": str(nilai["deadline"]), "temuan_di_luar_scope": di_luar},
    )
    return detail_proyek(proyek["id"], conn, pm)
