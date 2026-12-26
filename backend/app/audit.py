from typing import Literal

from fastapi import APIRouter

from app.keamanan import Koneksi
from app.kuota import batas_harian, terpakai
from app.proyek import PM

router = APIRouter(prefix="/api")
PER_HALAMAN = 50


@router.get("/audit")
def daftar_audit(
    conn: Koneksi,
    pm: PM,
    aktor: Literal["ai", "manusia"] | None = None,
    proyek_id: int | None = None,
    sebelum: int | None = None,
):
    """Terbaru dulu. 'sebelum' adalah id terakhir dari halaman sebelumnya."""
    baris = conn.execute(
        """WITH a AS (
               SELECT l.*, split_part(l.objek, ':', 1) AS jenis, split_part(l.objek, ':', 2)::bigint AS objek_id
               FROM audit_log l
           ), b AS (
               SELECT a.*, coalesce(s.proyek_id, t.proyek_id, r.proyek_id,
                                    CASE WHEN a.jenis = 'proyek' THEN a.objek_id END) AS proyek_id
               FROM a
               LEFT JOIN scope_versi s ON a.jenis = 'scope_versi' AND s.id = a.objek_id
               LEFT JOIN temuan t ON a.jenis = 'temuan' AND t.id = a.objek_id
               LEFT JOIN laporan r ON a.jenis = 'laporan' AND r.id = a.objek_id
           )
           SELECT b.id, b.waktu, b.aksi, b.objek, b.detail, b.proyek_id, p.nama AS proyek,
                  CASE WHEN b.aktor = 'ai' THEN 'ai' ELSE 'manusia' END AS aktor, u.nama, u.peran
           FROM b LEFT JOIN proyek p ON p.id = b.proyek_id
                  LEFT JOIN pengguna u ON b.aktor = 'pengguna:' || u.id
           WHERE (%(aktor)s::text IS NULL OR (b.aktor = 'ai') = (%(aktor)s = 'ai'))
             AND (%(proyek)s::bigint IS NULL OR b.proyek_id = %(proyek)s)
             AND (%(sebelum)s::bigint IS NULL OR b.id < %(sebelum)s)
           ORDER BY b.id DESC LIMIT %(batas)s""",
        {"aktor": aktor, "proyek": proyek_id, "sebelum": sebelum, "batas": PER_HALAMAN + 1},
    ).fetchall()
    return {
        "baris": baris[:PER_HALAMAN],
        "ada_lagi": len(baris) > PER_HALAMAN,
        "ai_hari_ini": {"terpakai": terpakai(conn), "batas": batas_harian()},
    }
