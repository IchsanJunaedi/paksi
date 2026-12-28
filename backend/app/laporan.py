from pathlib import Path
from typing import Annotated, Literal

import psycopg
from fastapi import APIRouter, HTTPException, Response
from fpdf.errors import FPDFException
from psycopg.types.json import Jsonb
from pydantic import BaseModel, StringConstraints

from app import config
from app.agen_laporan import susun_narasi
from app.aturan_temuan import kunci_proyek
from app.db import catat_audit
from app.keamanan import Koneksi, Pengguna
from app.docx_laporan import buat_docx
from app.pdf import buat_pdf
from app.kuota import WIB, alasan_ai_gagal
from app.proyek import PM, ambil_proyek, ambil_scope
from app.susun_laporan import PENANDA_KOSONG, SEVERITY, susun_laporan, tanggal
from app.temuan import TW, Alasan

router = APIRouter(prefix="/api")
BISA_DIEDIT = ["draf", "dikembalikan"]


class Generate(BaseModel):
    jenis: Literal["pretest", "retest", "final"] = "pretest"
    pakai_ai: bool = True


class IsiLaporan(BaseModel):
    isi_markdown: Annotated[str, StringConstraints(min_length=1, max_length=500_000)]


def temuan_terkirim(conn: psycopg.Connection, proyek_id: int, jenis: str = "pretest") -> list[dict]:
    """Semua yang sudah dikirim Red Team dan masih di dalam scope, termasuk yang belum diterima.
    Untuk retest dan final, tiap temuan membawa hasil retest terakhirnya."""
    daftar = conn.execute(
        """SELECT t.id, t.judul, t.target, t.deskripsi, t.langkah, t.dampak, t.severity, t.cvss_vektor, t.saran,
               coalesce((SELECT jsonb_agg(jsonb_build_object('id', e.id, 'nama_file', e.nama_file,
                         'keterangan', e.keterangan) ORDER BY e.id)
                         FROM evidence e WHERE e.temuan_id = t.id AND e.retest_id IS NULL), '[]') AS evidence,
               (SELECT jsonb_build_object('id', r.id, 'hasil', r.hasil, 'catatan', r.catatan,
                         'tanggal', to_char(r.dibuat_pada AT TIME ZONE 'Asia/Jakarta', 'YYYY-MM-DD'),
                         'evidence', (SELECT coalesce(jsonb_agg(jsonb_build_object('id', e.id, 'nama_file', e.nama_file,
                                      'keterangan', e.keterangan) ORDER BY e.id), '[]')
                                      FROM evidence e WHERE e.retest_id = r.id))
                FROM retest r WHERE r.temuan_id = t.id ORDER BY r.id DESC LIMIT 1) AS retest
           FROM temuan t WHERE t.proyek_id = %s AND t.terkirim AND NOT t.di_luar_scope ORDER BY t.id""",
        (proyek_id,),
    ).fetchall()
    if jenis == "pretest":
        for t in daftar:
            del t["retest"]
    return sorted(daftar, key=lambda t: SEVERITY.index(t["severity"]) if t["severity"] else len(SEVERITY))


def ambil_method(conn: psycopg.Connection, proyek_id: int) -> str:
    return conn.execute("SELECT method FROM proyek WHERE id = %s", (proyek_id,)).fetchone()["method"]


def _acuan(conn: psycopg.Connection, proyek_id: int) -> dict | None:
    """Laporan pretest terakhir yang disetujui, sebagai pembanding retest dan final."""
    l = conn.execute(
        """SELECT id, versi, disetujui_pada FROM laporan
           WHERE proyek_id = %s AND jenis = 'pretest' AND status = 'disetujui' ORDER BY versi DESC LIMIT 1""",
        (proyek_id,),
    ).fetchone()
    if l is None:
        return None
    return {"id": l["id"], "versi": l["versi"], "tanggal": l["disetujui_pada"].astimezone(WIB), "temuan_ids": set(_salinan(conn, l["id"]))}


def _salinan(conn: psycopg.Connection, laporan_id: int) -> dict[int, dict]:
    baris = conn.execute("SELECT temuan_id, isi FROM laporan_temuan WHERE laporan_id = %s", (laporan_id,))
    return {b["temuan_id"]: b["isi"] for b in baris}


def _masalah(conn: psycopg.Connection, laporan: dict) -> list[str]:
    """Alasan laporan ini belum boleh diajukan atau disetujui."""
    masalah = []
    scope = ambil_scope(conn, laporan["proyek_id"], disetujui=True)
    if scope["id"] != laporan["scope_versi_id"]:
        masalah.append("Scope sudah berganti versi sejak draf dibuat. Generate ulang laporan.")
    if ambil_method(conn, laporan["proyek_id"]) != laporan["method"]:
        masalah.append("Metode proyek berubah sejak draf dibuat. Generate ulang laporan.")
    kini = {t["id"]: t for t in temuan_terkirim(conn, laporan["proyek_id"], laporan["jenis"])}
    salinan = _salinan(conn, laporan["id"])
    basi = [i for i, isi in salinan.items() if kini.get(i) != isi]
    if basi:
        nomor = ", ".join(f"#{i}" for i in sorted(basi))
        masalah.append(f"Temuan {nomor} berubah, ditarik, atau diuji ulang sejak draf dibuat. Generate ulang laporan.")
    belum = conn.execute(
        "SELECT id FROM temuan WHERE id = ANY(%s) AND status <> 'diterima' ORDER BY id", ([i for i in salinan if i not in basi],)
    ).fetchall()
    if belum:
        nomor = ", ".join(f"#{t['id']}" for t in belum)
        masalah.append(f"Temuan {nomor} belum diterima. Terima atau kembalikan dulu di bagian Temuan.")
    if PENANDA_KOSONG in laporan["isi_markdown"]:
        masalah.append(f"Masih ada bagian bertanda {PENANDA_KOSONG} ...] yang belum diisi.")
    return masalah


def _daftar(conn: psycopg.Connection, proyek_id: int, hanya_disetujui: bool = False) -> list[dict]:
    daftar = conn.execute(
        """SELECT id, proyek_id, jenis, versi, method, scope_versi_id, isi_markdown, status, alasan_kembali, disetujui_pada
           FROM laporan WHERE proyek_id = %s AND (NOT %s OR status = 'disetujui') ORDER BY id DESC""",
        (proyek_id, hanya_disetujui),
    ).fetchall()
    for n, l in enumerate(daftar):
        l["terbaru"] = n == 0
        aktif = n == 0 and l["status"] != "disetujui"
        l["masalah"] = _masalah(conn, l) if aktif else []
        termuat = set(_salinan(conn, l["id"]))
        l["temuan_belum_masuk"] = (
            [t["id"] for t in temuan_terkirim(conn, proyek_id, l["jenis"]) if t["id"] not in termuat] if aktif else []
        )
    return daftar


def _ambil_terkunci(conn: psycopg.Connection, laporan_id: int, pengguna: dict, status: list[str]) -> dict:
    awal = conn.execute("SELECT proyek_id FROM laporan WHERE id = %s", (laporan_id,)).fetchone()
    if awal is None:
        raise HTTPException(404, "Laporan tidak ditemukan.")
    ambil_proyek(conn, awal["proyek_id"], pengguna)
    kunci_proyek(conn, awal["proyek_id"])
    terbaru = _daftar(conn, awal["proyek_id"])[0]
    if terbaru["id"] != laporan_id:
        raise HTTPException(409, "Ada versi laporan yang lebih baru. Muat ulang halaman.")
    if terbaru["status"] not in status:
        raise HTTPException(409, f"Laporan berstatus {terbaru['status']}, jadi aksi ini tidak bisa dilakukan.")
    return terbaru


def _ubah_status_proyek(conn: psycopg.Connection, proyek_id: int, status: str) -> None:
    conn.execute("UPDATE proyek SET status = %s WHERE id = %s", (status, proyek_id))


def _bahan(conn: psycopg.Connection, proyek_id: int, tw: dict, jenis: str) -> tuple[dict, dict, list[dict]]:
    """Dijalankan dengan proyek terkunci."""
    proyek = ambil_proyek(conn, proyek_id, tw)
    scope = ambil_scope(conn, proyek_id, disetujui=True)
    if scope is None:
        raise HTTPException(422, "Laporan hanya bisa dibuat setelah scope disetujui.")
    if conn.execute("SELECT 1 FROM laporan WHERE proyek_id = %s AND status = 'diajukan'", (proyek_id,)).fetchone():
        raise HTTPException(409, "Laporan sedang diperiksa PM. Tunggu keputusannya dulu.")
    temuan = temuan_terkirim(conn, proyek_id, jenis)
    if not temuan:
        raise HTTPException(422, "Belum ada temuan yang dikirim Red Team.")
    if jenis == "retest" and not any(t["retest"] for t in temuan):
        raise HTTPException(422, "Belum ada hasil retest. Red Team perlu mencatatnya dulu di temuan yang diuji ulang.")
    return proyek, scope, temuan


@router.get("/proyek/{proyek_id}/laporan")
def daftar_laporan(proyek_id: int, conn: Koneksi, pengguna: Pengguna):
    """Red Team hanya melihat laporan yang sudah disetujui."""
    ambil_proyek(conn, proyek_id, pengguna)
    return _daftar(conn, proyek_id, hanya_disetujui=pengguna["peran"] == "redteam")


def simpan_laporan(
    conn: psycopg.Connection, proyek: dict, scope: dict, temuan: list[dict], narasi: dict | None, jenis: str = "pretest"
) -> int:
    """Buat versi draf baru beserta salinan temuannya."""
    dikirim = {
        int(b["objek"].removeprefix("temuan:")): b["waktu"].astimezone(WIB)
        for b in conn.execute(
            "SELECT objek, min(waktu) AS waktu FROM audit_log WHERE aksi = 'kirim_temuan' AND objek = ANY(%s) GROUP BY objek",
            ([f"temuan:{t['id']}" for t in temuan],),
        )
    }
    acuan = _acuan(conn, proyek["id"]) if jenis != "pretest" else None
    laporan_id = conn.execute(
        """INSERT INTO laporan (proyek_id, jenis, versi, scope_versi_id, isi_markdown, laporan_acuan_id, nama_proyek, method)
           SELECT %(proyek)s, %(jenis)s, coalesce(max(versi), 0) + 1, %(scope)s, %(isi)s, %(acuan)s, %(nama)s, %(method)s
           FROM laporan WHERE proyek_id = %(proyek)s AND jenis = %(jenis)s RETURNING id""",
        {
            "proyek": proyek["id"], "jenis": jenis, "scope": scope["id"], "acuan": acuan and acuan["id"],
            "isi": susun_laporan(proyek, scope, temuan, narasi, dikirim, acuan),
            "nama": proyek["nama"], "method": proyek["method"],
        },
    ).fetchone()["id"]
    for t in temuan:
        conn.execute(
            "INSERT INTO laporan_temuan (laporan_id, temuan_id, isi) VALUES (%s, %s, %s)", (laporan_id, t["id"], Jsonb(t))
        )
    _ubah_status_proyek(conn, proyek["id"], "berjalan")
    return laporan_id


@router.post("/proyek/{proyek_id}/laporan/generate", status_code=201)
def generate_laporan(proyek_id: int, data: Generate, conn: Koneksi, tw: TW):
    ambil_proyek(conn, proyek_id, tw)
    kunci_proyek(conn, proyek_id)
    proyek, scope, temuan = _bahan(conn, proyek_id, tw, data.jenis)
    conn.commit()  # lepas kunci selama menunggu AI

    narasi = dikembalikan = None
    if data.pakai_ai:
        narasi, dikembalikan = susun_narasi(conn, proyek, scope, temuan, data.jenis)
    if dikembalikan:
        return {"ai_berhasil": True, "ai_pesan": None, "temuan_dikembalikan": dikembalikan, "laporan": _daftar(conn, proyek_id)}

    kunci_proyek(conn, proyek_id)
    proyek_kini, scope_kini, temuan_kini = _bahan(conn, proyek_id, tw, data.jenis)
    if proyek_kini["method"] != proyek["method"] or scope_kini["id"] != scope["id"] or temuan_kini != temuan:
        raise HTTPException(409, "Temuan atau scope berubah saat laporan disusun. Coba generate lagi.")
    laporan_id = simpan_laporan(conn, proyek, scope, temuan, narasi, data.jenis)
    catat_audit(
        conn, f"pengguna:{tw['id']}", "generate_laporan", f"laporan:{laporan_id}",
        {"jenis": data.jenis, "pakai_ai": data.pakai_ai, "ai_berhasil": narasi is not None},
    )
    return {
        "ai_berhasil": narasi is not None,
        "ai_pesan": alasan_ai_gagal(conn, narasi is not None) if data.pakai_ai else None,
        "temuan_dikembalikan": None,
        "laporan": _daftar(conn, proyek_id),
    }


@router.put("/laporan/{laporan_id}")
def ubah_laporan(laporan_id: int, data: IsiLaporan, conn: Koneksi, tw: TW):
    laporan = _ambil_terkunci(conn, laporan_id, tw, BISA_DIEDIT)
    isi = data.isi_markdown.replace("\x00", "")
    conn.execute("UPDATE laporan SET isi_markdown = %s WHERE id = %s", (isi, laporan_id))
    catat_audit(conn, f"pengguna:{tw['id']}", "ubah_laporan", f"laporan:{laporan_id}")
    return _daftar(conn, laporan["proyek_id"])


@router.post("/laporan/{laporan_id}/ajukan")
def ajukan_laporan(laporan_id: int, conn: Koneksi, tw: TW):
    laporan = _ambil_terkunci(conn, laporan_id, tw, BISA_DIEDIT)
    if laporan["masalah"]:
        raise HTTPException(422, " ".join(laporan["masalah"]))
    conn.execute("UPDATE laporan SET status = 'diajukan', alasan_kembali = NULL WHERE id = %s", (laporan_id,))
    _ubah_status_proyek(conn, laporan["proyek_id"], "review_laporan")
    catat_audit(conn, f"pengguna:{tw['id']}", "ajukan_laporan", f"laporan:{laporan_id}")
    return _daftar(conn, laporan["proyek_id"])


@router.post("/laporan/{laporan_id}/kembalikan")
def kembalikan_laporan(laporan_id: int, data: Alasan, conn: Koneksi, pm: PM):
    laporan = _ambil_terkunci(conn, laporan_id, pm, ["diajukan"])
    conn.execute(
        "UPDATE laporan SET status = 'dikembalikan', alasan_kembali = %s WHERE id = %s", (data.alasan, laporan_id)
    )
    _ubah_status_proyek(conn, laporan["proyek_id"], "berjalan")
    catat_audit(conn, f"pengguna:{pm['id']}", "kembalikan_laporan", f"laporan:{laporan_id}", {"alasan": data.alasan})
    return _daftar(conn, laporan["proyek_id"])


@router.post("/laporan/{laporan_id}/setujui")
def setujui_laporan(laporan_id: int, conn: Koneksi, pm: PM):
    laporan = _ambil_terkunci(conn, laporan_id, pm, ["diajukan"])
    if laporan["masalah"]:
        raise HTTPException(422, " ".join(laporan["masalah"]))
    conn.execute(
        "UPDATE laporan SET status = 'disetujui', disetujui_oleh = %s, disetujui_pada = now() WHERE id = %s",
        (pm["id"], laporan_id),
    )
    _ubah_status_proyek(conn, laporan["proyek_id"], "selesai")
    catat_audit(conn, f"pengguna:{pm['id']}", "setujui_laporan", f"laporan:{laporan_id}")
    return _daftar(conn, laporan["proyek_id"])


def _depan(
    conn: psycopg.Connection, l: dict, proyek: dict, temuan_ids: list[int], retest_ids: list[int]
) -> list[tuple[str, list[list[str]]]]:
    """Bagian sebelum isi laporan. Disusun saat diunduh dari audit, jadi selalu sesuai keadaan laporan."""
    wib = lambda t: tanggal(t.astimezone(WIB)) if t else "-"  # noqa: E731
    penguji = [
        p["nama"]
        for p in conn.execute(
            """SELECT u.nama FROM temuan t JOIN pengguna u ON u.id = t.dibuat_oleh WHERE t.id = ANY(%s)
               UNION SELECT u.nama FROM retest r JOIN pengguna u ON u.id = r.dibuat_oleh WHERE r.id = ANY(%s) ORDER BY nama""",
            (temuan_ids, retest_ids),
        )
    ]
    diterima = conn.execute(
        """SELECT max(waktu) AS waktu FROM audit_log WHERE objek = ANY(%s) AND waktu <= coalesce(%s, now())
           AND (aksi = 'terima_temuan' OR (aksi = 'tool:terima_temuan' AND (detail->>'berhasil')::boolean))""",
        ([f"temuan:{i}" for i in temuan_ids], l["disetujui_pada"]),
    ).fetchone()["waktu"]
    pengaju = conn.execute(
        """SELECT u.nama, a.waktu FROM audit_log a JOIN pengguna u ON a.aktor = 'pengguna:' || u.id
           WHERE a.aksi = 'ajukan_laporan' AND a.objek = %s ORDER BY a.id DESC LIMIT 1""",
        (f"laporan:{l['id']}",),
    ).fetchone()
    versi = conn.execute(
        """SELECT l.versi, a.waktu, u.nama FROM laporan l
           LEFT JOIN audit_log a ON a.aksi = 'generate_laporan' AND a.objek = 'laporan:' || l.id
           LEFT JOIN pengguna u ON a.aktor = 'pengguna:' || u.id
           WHERE l.proyek_id = %s AND l.jenis = %s AND l.versi <= %s ORDER BY l.versi""",
        (l["proyek_id"], l["jenis"], l["versi"]),
    ).fetchall()
    penyusun = pengaju["nama"] if pengaju else versi[-1]["nama"] or "-"
    penyetuju = l["penyetuju"] or "Menunggu persetujuan"
    return [
        ("DETAIL DOKUMEN", [
            ["Keterangan", "Isi"],
            ["Nama dokumen", f"Laporan Pengujian Keamanan {l['nama_proyek']}"],
            ["Nomor dokumen", f"PAKSI-{l['proyek_id']}-{l['jenis'].upper()}-V{l['versi']}"],
            ["Klien", proyek["klien"]],
            ["Jenis laporan", l["jenis"].capitalize()],
            ["Status", "Disetujui" if l["disetujui_pada"] else "Draf"],
        ]),
        ("OTORITAS DOKUMEN", [
            ["Peran", "Nama", "Tanggal", "Tanda tangan"],
            ["Penguji (Red Team)", ", ".join(penguji), wib(diterima), ""],
            ["Penyusun (Technical Writer)", penyusun, wib(pengaju and pengaju["waktu"]), ""],
            ["Penyetuju (PM)", penyetuju, wib(l["disetujui_pada"]), ""],
            ["Penyetuju (Klien)", "", "", ""],
        ]),
        ("VERSI DOKUMEN", [
            ["Versi", "Tanggal", "Penyusun", "Keterangan"],
            *[[str(v["versi"]), wib(v["waktu"]), v["nama"] or "-", "Revisi" if n else "Versi awal"] for n, v in enumerate(versi)],
        ]),
        ("TIM PENGUJI", [
            ["Nama", "Peran"],
            *[[nama, "Red Team"] for nama in penguji],
            [penyusun, "Technical Writer"],
            *([[l["penyetuju"], "Project Manager"]] if l["penyetuju"] else []),
        ]),
    ]  # fmt: skip


def _bahan_unduhan(conn: psycopg.Connection, laporan_id: int, pengguna: dict) -> tuple[dict, list, dict[int, Path], list[str]]:
    """Laporan, bagian depan, berkas evidence yang boleh dibuka, dan kop."""
    l = conn.execute(
        """SELECT l.*, u.nama AS penyetuju FROM laporan l LEFT JOIN pengguna u ON u.id = l.disetujui_oleh
           WHERE l.id = %s""",
        (laporan_id,),
    ).fetchone()
    if l is None:
        raise HTTPException(404, "Laporan tidak ditemukan.")
    proyek = ambil_proyek(conn, l["proyek_id"], pengguna)
    salinan = _salinan(conn, laporan_id)
    evidence_ids = [e["id"] for t in salinan.values() for e in [*t["evidence"], *((t.get("retest") or {}).get("evidence", []))]]
    berkas = {
        e["id"]: config.FOLDER_UPLOAD / e["path"]
        for e in conn.execute("SELECT id, path FROM evidence WHERE id = ANY(%s)", (evidence_ids,))
    }
    tgl = tanggal(l["disetujui_pada"].astimezone(WIB)) if l["disetujui_pada"] else "DRAF, belum disetujui PM"
    kop = [
        "LAPORAN PENGUJIAN KEAMANAN",
        l["nama_proyek"],
        f"{proyek['klien']}  |  Laporan {l['jenis'].capitalize()}  |  Versi {l['versi']}  |  {tgl}",
    ]
    return l, _depan(conn, l, proyek, list(salinan), [t["retest"]["id"] for t in salinan.values() if t.get("retest")]), berkas, kop


def _unduhan(l: dict, isi: bytes, tipe: str, akhiran: str) -> Response:
    return Response(
        isi,
        media_type=tipe,
        headers={
            "Content-Disposition": f'attachment; filename="laporan-{l["jenis"]}-proyek{l["proyek_id"]}-v{l["versi"]}{akhiran}"',
            "X-Content-Type-Options": "nosniff",
            "Cache-Control": "private, no-store",
        },
    )


@router.get("/laporan/{laporan_id}/pdf")
def unduh_pdf(laporan_id: int, conn: Koneksi, pengguna: Pengguna):
    l, depan, berkas, kop = _bahan_unduhan(conn, laporan_id, pengguna)
    if l["status"] != "disetujui":
        raise HTTPException(409, "PDF hanya bisa diunduh setelah laporan disetujui.")
    try:
        isi = buat_pdf(kop, depan, l["isi_markdown"], berkas)
    except FPDFException as e:
        raise HTTPException(500, "PDF gagal dibuat. Periksa tabel atau baris yang terlalu panjang.") from e
    catat_audit(conn, f"pengguna:{pengguna['id']}", "unduh_pdf", f"laporan:{laporan_id}")
    return _unduhan(l, isi, "application/pdf", ".pdf")


@router.get("/laporan/{laporan_id}/docx")
def unduh_docx(laporan_id: int, conn: Koneksi, tw: TW):
    """Bahan kerja TW, boleh sejak masih draf. Perubahan di Word tidak kembali ke PAKSI."""
    l, depan, berkas, kop = _bahan_unduhan(conn, laporan_id, tw)
    disetujui = l["status"] == "disetujui"
    isi = buat_docx(kop, depan, l["isi_markdown"], berkas)
    catat_audit(conn, f"pengguna:{tw['id']}", "unduh_docx", f"laporan:{laporan_id}")
    tipe = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    return _unduhan(l, isi, tipe, ".docx" if disetujui else "-draf.docx")
