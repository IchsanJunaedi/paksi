from datetime import date
from typing import Annotated

import psycopg
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, StringConstraints

from app.agen_scope import Method
from app.db import catat_audit
from app.keamanan import Koneksi, Pengguna, wajib_peran
from app.kuota import hari_ini

router = APIRouter(prefix="/api")
PM = Annotated[dict, Depends(wajib_peran("pm"))]
Nama = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]


class KlienBaru(BaseModel):
    nama: Nama


class ProyekBaru(BaseModel):
    klien_id: int
    nama: Nama
    method: Method
    deadline: date


class UbahProyek(BaseModel):
    nama: Nama
    method: Method
    deadline: date


class Anggota(BaseModel):
    pengguna_ids: list[int]


def ambil_proyek(conn: psycopg.Connection, proyek_id: int, pengguna: dict) -> dict:
    """404 kalau tidak ada atau pengguna (selain PM) tidak di-assign, supaya keberadaannya tidak bocor."""
    proyek = conn.execute(
        """SELECT p.id, p.nama, p.method, p.deadline, p.status, p.klien_id, k.nama AS klien
           FROM proyek p JOIN klien k ON k.id = p.klien_id
           WHERE p.id = %s AND (%s = 'pm' OR EXISTS (
               SELECT 1 FROM anggota_proyek a WHERE a.proyek_id = p.id AND a.pengguna_id = %s))""",
        (proyek_id, pengguna["peran"], pengguna["id"]),
    ).fetchone()
    if proyek is None:
        raise HTTPException(404, "Proyek tidak ditemukan.")
    return proyek


def ambil_scope(conn: psycopg.Connection, proyek_id: int, disetujui: bool) -> dict | None:
    """Versi terbaru yang sudah disetujui, atau versi yang menunggu persetujuan."""
    terbaru = conn.execute(
        """SELECT id, nomor_versi, file_asli, method, periode_mulai, periode_selesai, deadline, info_kurang,
                  disetujui_pada
           FROM scope_versi WHERE proyek_id = %s AND (NOT %s OR disetujui_pada IS NOT NULL)
           ORDER BY nomor_versi DESC LIMIT 1""",
        (proyek_id, disetujui),
    ).fetchone()
    if terbaru is None or (not disetujui and terbaru["disetujui_pada"]):
        return None
    terbaru["items"] = conn.execute(
        "SELECT jenis, tipe, nilai FROM scope_item WHERE scope_versi_id = %s ORDER BY id", (terbaru["id"],)
    ).fetchall()
    return terbaru


@router.get("/klien")
def daftar_klien(conn: Koneksi, pm: PM):
    return conn.execute("SELECT id, nama FROM klien ORDER BY nama, id").fetchall()


@router.post("/klien", status_code=201)
def buat_klien(data: KlienBaru, conn: Koneksi, pm: PM):
    klien = conn.execute("INSERT INTO klien (nama) VALUES (%s) RETURNING id, nama", (data.nama,)).fetchone()
    catat_audit(conn, f"pengguna:{pm['id']}", "buat_klien", f"klien:{klien['id']}")
    return klien


@router.get("/proyek")
def daftar_proyek(conn: Koneksi, pengguna: Pengguna):
    """Termasuk angka untuk dashboard: sisa hari dan apa yang menunggu tindakan."""
    return conn.execute(
        """WITH temuan_retest AS (  -- hasil retest terakhir tiap temuan
               SELECT DISTINCT ON (r.temuan_id) r.id, r.temuan_id, r.hasil, t.proyek_id
               FROM retest r JOIN temuan t ON t.id = r.temuan_id ORDER BY r.temuan_id, r.id DESC)
           SELECT p.id, p.nama, p.method, p.deadline, p.status, k.nama AS klien, p.deadline - %s AS sisa_hari,
                  (SELECT count(*) FROM temuan t WHERE t.proyek_id = p.id) AS temuan_total,
                  (SELECT count(*) FROM temuan t WHERE t.proyek_id = p.id AND t.status = 'diterima') AS temuan_diterima,
                  (SELECT count(*) FROM temuan t WHERE t.proyek_id = p.id AND t.terkirim AND NOT t.di_luar_scope
                      AND t.status <> 'diterima') AS temuan_dikirim,
                  (SELECT count(*) FROM temuan t WHERE t.proyek_id = p.id AND t.status = 'perlu_perbaikan')
                      AS temuan_perlu_perbaikan,
                  coalesce((SELECT s.disetujui_pada IS NULL FROM scope_versi s WHERE s.proyek_id = p.id
                            ORDER BY s.nomor_versi DESC LIMIT 1), false) AS scope_menunggu,
                  (SELECT count(*) FROM temuan t WHERE t.proyek_id = p.id AND t.dibuat_oleh = %s) AS temuan_saya,
                  -- Red Team tidak melihat laporan yang belum disetujui, termasuk statusnya.
                  (SELECT l.status FROM laporan l WHERE l.proyek_id = p.id AND (%s <> 'redteam' OR l.status = 'disetujui')
                   ORDER BY l.id DESC LIMIT 1) AS status_laporan,
                  (SELECT count(*) FROM temuan t WHERE %s <> 'redteam' AND t.proyek_id = p.id AND t.terkirim
                      AND NOT t.di_luar_scope AND NOT EXISTS (
                          SELECT 1 FROM laporan_temuan lt WHERE lt.temuan_id = t.id AND lt.laporan_id = (
                              SELECT max(l.id) FROM laporan l WHERE l.proyek_id = p.id))) AS temuan_belum_dilaporkan,
                  (SELECT count(*) FROM temuan_retest r WHERE r.proyek_id = p.id) AS temuan_diuji_ulang,
                  (SELECT count(*) FROM temuan_retest r WHERE r.proyek_id = p.id AND r.hasil = 'diperbaiki') AS temuan_closed,
                  (SELECT count(*) FROM temuan_retest r WHERE %s <> 'redteam' AND r.proyek_id = p.id AND NOT EXISTS (
                      SELECT 1 FROM laporan_temuan lt WHERE lt.temuan_id = r.temuan_id
                          AND (lt.isi->'retest'->>'id')::bigint = r.id
                          AND lt.laporan_id = (SELECT max(l.id) FROM laporan l WHERE l.proyek_id = p.id)))
                      AS retest_belum_dilaporkan,
                  coalesce((SELECT jsonb_object_agg(a.tipe, a.n) FROM (
                      SELECT i.tipe, count(*) AS n FROM scope_item i
                      WHERE i.jenis = 'in_scope' AND i.scope_versi_id = (
                          SELECT s.id FROM scope_versi s WHERE s.proyek_id = p.id AND s.disetujui_pada IS NOT NULL
                          ORDER BY s.nomor_versi DESC LIMIT 1)
                      GROUP BY i.tipe) a), '{}') AS aset
           FROM proyek p JOIN klien k ON k.id = p.klien_id
           WHERE %s = 'pm' OR EXISTS (
               SELECT 1 FROM anggota_proyek a WHERE a.proyek_id = p.id AND a.pengguna_id = %s)
           ORDER BY (p.status = 'selesai'), p.deadline, p.id""",
        (hari_ini(), pengguna["id"], *[pengguna["peran"]] * 4, pengguna["id"]),
    ).fetchall()


@router.post("/proyek", status_code=201)
def buat_proyek(data: ProyekBaru, conn: Koneksi, pm: PM):
    if not conn.execute("SELECT 1 FROM klien WHERE id = %s", (data.klien_id,)).fetchone():
        raise HTTPException(404, "Klien tidak ditemukan.")
    proyek = conn.execute(
        "INSERT INTO proyek (klien_id, nama, method, deadline) VALUES (%s, %s, %s, %s) RETURNING id",
        (data.klien_id, data.nama, data.method, data.deadline),
    ).fetchone()
    catat_audit(conn, f"pengguna:{pm['id']}", "buat_proyek", f"proyek:{proyek['id']}")
    return ambil_proyek(conn, proyek["id"], pm)


@router.put("/proyek/{proyek_id}")
def ubah_proyek(proyek_id: int, data: UbahProyek, conn: Koneksi, pm: PM):
    conn.execute("SELECT 1 FROM proyek WHERE id = %s FOR UPDATE", (proyek_id,))
    lama = ambil_proyek(conn, proyek_id, pm)
    if conn.execute("SELECT 1 FROM laporan WHERE proyek_id = %s AND status = 'diajukan'", (proyek_id,)).fetchone():
        raise HTTPException(409, "Ada laporan yang menunggu keputusan Anda. Setujui atau kembalikan dulu.")
    berubah = {k: {"lama": str(lama[k]), "baru": str(v)} for k, v in data.model_dump().items() if lama[k] != v}
    if berubah:
        conn.execute(
            "UPDATE proyek SET nama = %s, method = %s, deadline = %s WHERE id = %s",
            (data.nama, data.method, data.deadline, proyek_id),
        )
        catat_audit(conn, f"pengguna:{pm['id']}", "ubah_proyek", f"proyek:{proyek_id}", berubah)
    return detail_proyek(proyek_id, conn, pm)


@router.get("/proyek/{proyek_id}")
def detail_proyek(proyek_id: int, conn: Koneksi, pengguna: Pengguna):
    proyek = ambil_proyek(conn, proyek_id, pengguna)
    berlaku = ambil_scope(conn, proyek_id, disetujui=True)
    menunggu = ambil_scope(conn, proyek_id, disetujui=False)
    proyek["anggota"] = conn.execute(
        """SELECT u.id, u.nama, u.peran FROM anggota_proyek a JOIN pengguna u ON u.id = a.pengguna_id
           WHERE a.proyek_id = %s ORDER BY u.nama""",
        (proyek_id,),
    ).fetchall()
    proyek["ada_scope_menunggu"] = menunggu is not None
    if pengguna["peran"] == "pm":
        proyek["scope_menunggu"] = menunggu
        proyek["calon_anggota"] = conn.execute(
            "SELECT id, nama, peran FROM pengguna WHERE peran IN ('redteam', 'tw') ORDER BY nama"
        ).fetchall()
    elif berlaku:
        # File mentah dan pertanyaan terbuka hanya untuk PM; tim memakai hasil yang sudah disetujui.
        del berlaku["file_asli"], berlaku["info_kurang"]
    proyek["scope_berlaku"] = berlaku
    return proyek


@router.post("/proyek/{proyek_id}/anggota")
def atur_anggota(proyek_id: int, data: Anggota, conn: Koneksi, pm: PM):
    """Ganti susunan tim dengan daftar yang dikirim."""
    ambil_proyek(conn, proyek_id, pm)
    ids = sorted(set(data.pengguna_ids))
    sah = conn.execute(
        "SELECT count(*) AS n FROM pengguna WHERE id = ANY(%s) AND peran IN ('redteam', 'tw')", (ids,)
    ).fetchone()["n"]
    if sah != len(ids):
        raise HTTPException(422, "Anggota tim harus Red Team atau Technical Writer yang terdaftar.")
    conn.execute("DELETE FROM anggota_proyek WHERE proyek_id = %s", (proyek_id,))
    conn.execute(
        "INSERT INTO anggota_proyek (proyek_id, pengguna_id) SELECT %s, unnest(%s::bigint[])", (proyek_id, ids)
    )
    catat_audit(conn, f"pengguna:{pm['id']}", "atur_anggota", f"proyek:{proyek_id}", {"pengguna_ids": ids})
    return detail_proyek(proyek_id, conn, pm)
