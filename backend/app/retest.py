"""Hasil uji ulang per temuan, dicatat Red Team. Catatan lama tidak pernah diubah atau dihapus."""

from typing import Annotated, Literal

from fastapi import APIRouter, Form, HTTPException, UploadFile
from pydantic import StringConstraints

from app import config
from app.aturan_temuan import AturanDilanggar, buka_lagi_proyek, kunci_proyek, pastikan_target_boleh
from app.db import catat_audit
from app.keamanan import Koneksi
from app.temuan import RedTeam, ambil_temuan, baca_file, satu_temuan, tolak

router = APIRouter(prefix="/api")
MAKS_BUKTI_RETEST = 5


@router.post("/temuan/{temuan_id}/retest", status_code=201)
def catat_retest(
    temuan_id: int,
    hasil: Annotated[Literal["diperbaiki", "sebagian", "belum"], Form()],
    catatan: Annotated[str, StringConstraints(strip_whitespace=True, min_length=5, max_length=5000), Form()],
    file: list[UploadFile],
    conn: Koneksi,
    rt: RedTeam,
):
    temuan = ambil_temuan(conn, temuan_id, rt)
    if len(file) > MAKS_BUKTI_RETEST:
        raise HTTPException(422, f"Maksimal {MAKS_BUKTI_RETEST} bukti per retest.")
    berkas = [baca_file(f) for f in file]

    kunci_proyek(conn, temuan["proyek_id"])
    temuan = ambil_temuan(conn, temuan_id, rt)
    if temuan["status"] != "diterima":
        raise HTTPException(409, "Retest hanya untuk temuan yang sudah diterima.")
    try:
        pastikan_target_boleh(conn, temuan["proyek_id"], temuan["target"])
    except AturanDilanggar as e:
        raise tolak(e) from e
    retest_id = conn.execute(
        "INSERT INTO retest (temuan_id, hasil, catatan, dibuat_oleh) VALUES (%s, %s, %s, %s) RETURNING id",
        (temuan_id, hasil, catatan.replace("\x00", ""), rt["id"]),
    ).fetchone()["id"]
    for nama, path, _ in berkas:
        conn.execute(
            "INSERT INTO evidence (temuan_id, path, nama_file, keterangan, retest_id) VALUES (%s, %s, %s, '', %s)",
            (temuan_id, path, nama, retest_id),
        )
    buka_lagi_proyek(conn, temuan["proyek_id"])
    catat_audit(
        conn, f"pengguna:{rt['id']}", "catat_retest", f"temuan:{temuan_id}", {"hasil": hasil, "bukti": len(berkas)}
    )
    config.FOLDER_UPLOAD.mkdir(exist_ok=True)
    for _, path, isi in berkas:
        (config.FOLDER_UPLOAD / path).write_bytes(isi)
    return satu_temuan(conn, temuan)
