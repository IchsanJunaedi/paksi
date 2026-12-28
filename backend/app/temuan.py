import uuid
from pathlib import Path
from typing import Annotated, Literal

import psycopg
from fastapi import APIRouter, Depends, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse
from pydantic import BaseModel, StringConstraints, field_validator, model_validator

from app import config
from app.agen_temuan import periksa_temuan_dengan_ai
from app.aturan_temuan import AturanDilanggar, buka_lagi_proyek, kembalikan, kunci_proyek, pastikan_target_boleh, terima
from app.db import catat_audit
from app.keamanan import Koneksi, Pengguna, wajib_peran
from app.kuota import alasan_ai_gagal
from app.pencocokan import cek_target
from app.cvss_skor import hitung, periksa_vektor
from app.proyek import ambil_proyek, ambil_scope

router = APIRouter(prefix="/api")
RedTeam = Annotated[dict, Depends(wajib_peran("redteam"))]
TW = Annotated[dict, Depends(wajib_peran("tw"))]

BISA_DIKIRIM = ["draft", "perlu_perbaikan"]
BISA_DIUBAH = [*BISA_DIKIRIM, "diterima"]  # yang diterima turun status begitu diubah
MAKS_EVIDENCE = 5 * 1024 * 1024
MAKS_JUMLAH_EVIDENCE = 10
TIPE_EVIDENCE = {
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".pdf": "application/pdf",
    ".txt": "text/plain; charset=utf-8",
}
AWALAN = {".png": b"\x89PNG\r\n\x1a\n", ".jpg": b"\xff\xd8\xff", ".jpeg": b"\xff\xd8\xff", ".pdf": b"%PDF-"}

Pendek = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=300)]
Panjang = Annotated[str, StringConstraints(strip_whitespace=True, max_length=20_000)]


class IsiTemuan(BaseModel):
    judul: Pendek
    target: Pendek
    deskripsi: Panjang = ""
    langkah: Panjang = ""
    dampak: Panjang = ""
    saran: Panjang = ""
    cvss_vektor: str | None = None
    severity: Literal["critical", "high", "medium", "low", "info"] | None = None

    @field_validator("cvss_vektor")
    @classmethod
    def _vektor_sah(cls, v: str | None) -> str | None:
        return periksa_vektor(v) if v else None

    @model_validator(mode="after")
    def _severity_dari_cvss(self):
        if self.cvss_vektor:
            self.severity = hitung(self.cvss_vektor)[1]
        return self


class Balasan(BaseModel):
    isi: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2000)]


class Alasan(BaseModel):
    alasan: Annotated[str, StringConstraints(strip_whitespace=True, min_length=5, max_length=2000)]


def tolak(e: AturanDilanggar) -> HTTPException:
    return HTTPException(422, {"pesan": e.pesan, "aturan": e.aturan, "scope_versi": e.versi})


def ambil_temuan(conn: psycopg.Connection, temuan_id: int, pengguna: dict) -> dict:
    temuan = conn.execute("SELECT id, proyek_id, status, target FROM temuan WHERE id = %s", (temuan_id,)).fetchone()
    if temuan is None:
        raise HTTPException(404, "Temuan tidak ditemukan.")
    ambil_proyek(conn, temuan["proyek_id"], pengguna)
    return temuan


def _daftar(conn: psycopg.Connection, proyek_id: int, temuan_id: int | None = None) -> list[dict]:
    daftar = conn.execute(
        """SELECT t.*, u.nama AS pembuat,
               coalesce((SELECT jsonb_agg(jsonb_build_object('id', e.id, 'nama_file', e.nama_file,
                         'keterangan', e.keterangan) ORDER BY e.id)
                         FROM evidence e WHERE e.temuan_id = t.id AND e.retest_id IS NULL), '[]') AS evidence,
               coalesce((SELECT jsonb_agg(jsonb_build_object('id', k.id, 'penulis', coalesce(p.nama, 'AI'),
                         'peran', p.peran, 'jenis', k.jenis, 'isi', k.isi, 'dibuat_pada', k.dibuat_pada) ORDER BY k.id)
                         FROM komentar k LEFT JOIN pengguna p ON p.id = k.pengguna_id
                         WHERE k.temuan_id = t.id), '[]') AS komentar,
               coalesce((SELECT jsonb_agg(jsonb_build_object('id', r.id, 'hasil', r.hasil, 'catatan', r.catatan,
                         'penguji', p.nama, 'dibuat_pada', r.dibuat_pada,
                         'evidence', (SELECT coalesce(jsonb_agg(jsonb_build_object('id', e.id, 'nama_file', e.nama_file,
                                      'keterangan', e.keterangan) ORDER BY e.id), '[]')
                                      FROM evidence e WHERE e.retest_id = r.id)) ORDER BY r.id DESC)
                         FROM retest r JOIN pengguna p ON p.id = r.dibuat_oleh
                         WHERE r.temuan_id = t.id), '[]') AS retest
           FROM temuan t JOIN pengguna u ON u.id = t.dibuat_oleh
           WHERE t.proyek_id = %s AND (%s::bigint IS NULL OR t.id = %s) ORDER BY t.id""",
        (proyek_id, temuan_id, temuan_id),
    ).fetchall()
    scope = ambil_scope(conn, proyek_id, disetujui=True)
    for t in daftar:
        t["penolakan_scope"] = None
        t["cvss_skor"] = hitung(t["cvss_vektor"])[0] if t["cvss_vektor"] else None
        if t["di_luar_scope"] and scope:
            _, alasan, aturan = cek_target(t["target"], scope["items"])
            t["penolakan_scope"] = {"pesan": alasan, "aturan": aturan, "scope_versi": scope["nomor_versi"]}
    return daftar


def satu_temuan(conn: psycopg.Connection, temuan: dict) -> dict:
    return _daftar(conn, temuan["proyek_id"], temuan["id"])[0]


def _kunci_untuk_diubah(conn: psycopg.Connection, temuan_id: int) -> dict:
    temuan = conn.execute("SELECT * FROM temuan WHERE id = %s FOR UPDATE", (temuan_id,)).fetchone()
    if temuan["status"] not in BISA_DIUBAH:
        raise HTTPException(409, "Temuan yang sedang diperiksa tidak bisa diubah.")
    return temuan


def _turunkan_status(conn: psycopg.Connection, temuan: dict) -> dict:
    """Temuan diterima yang isinya berubah harus dikirim dan diperiksa ulang. Mengembalikan detail audit."""
    conn.execute("UPDATE temuan SET terkirim = false WHERE id = %s", (temuan["id"],))
    if temuan["status"] != "diterima":
        return {}
    conn.execute("UPDATE temuan SET status = 'perlu_perbaikan' WHERE id = %s", (temuan["id"],))
    return {"status_lama": "diterima", "status_baru": "perlu_perbaikan"}


@router.get("/proyek/{proyek_id}/temuan")
def daftar_temuan(proyek_id: int, conn: Koneksi, pengguna: Pengguna):
    ambil_proyek(conn, proyek_id, pengguna)
    return _daftar(conn, proyek_id)


@router.post("/proyek/{proyek_id}/temuan", status_code=201)
def buat_temuan(proyek_id: int, data: IsiTemuan, conn: Koneksi, rt: RedTeam):
    ambil_proyek(conn, proyek_id, rt)
    kunci_proyek(conn, proyek_id)
    try:
        pastikan_target_boleh(conn, proyek_id, data.target)
    except AturanDilanggar as e:
        raise tolak(e) from e
    temuan = conn.execute(
        """INSERT INTO temuan (proyek_id, dibuat_oleh, judul, target, deskripsi, langkah, dampak, saran, cvss_vektor, severity)
           VALUES (%(proyek_id)s, %(rt)s, %(judul)s, %(target)s, %(deskripsi)s, %(langkah)s, %(dampak)s, %(saran)s,
                   %(cvss_vektor)s, %(severity)s) RETURNING id, proyek_id""",
        {**data.model_dump(), "proyek_id": proyek_id, "rt": rt["id"]},
    ).fetchone()
    catat_audit(conn, f"pengguna:{rt['id']}", "buat_temuan", f"temuan:{temuan['id']}")
    return satu_temuan(conn, temuan)


@router.put("/temuan/{temuan_id}")
def ubah_temuan(temuan_id: int, data: IsiTemuan, conn: Koneksi, rt: RedTeam):
    temuan = ambil_temuan(conn, temuan_id, rt)
    kunci_proyek(conn, temuan["proyek_id"])
    try:
        pastikan_target_boleh(conn, temuan["proyek_id"], data.target)
    except AturanDilanggar as e:
        raise tolak(e) from e
    lama = _kunci_untuk_diubah(conn, temuan_id)
    berubah = [k for k, v in data.model_dump().items() if lama[k] != v]
    if not berubah and not lama["di_luar_scope"]:
        return satu_temuan(conn, temuan)
    conn.execute(
        """UPDATE temuan SET judul = %(judul)s, target = %(target)s, deskripsi = %(deskripsi)s, langkah = %(langkah)s,
               dampak = %(dampak)s, saran = %(saran)s, cvss_vektor = %(cvss_vektor)s, severity = %(severity)s,
               di_luar_scope = false WHERE id = %(id)s""",
        {**data.model_dump(), "id": temuan_id},
    )
    detail = {"bidang": berubah, **_turunkan_status(conn, lama)}
    catat_audit(conn, f"pengguna:{rt['id']}", "ubah_temuan", f"temuan:{temuan_id}", detail)
    return satu_temuan(conn, temuan)


@router.post("/temuan/{temuan_id}/kirim")
def kirim_temuan(temuan_id: int, conn: Koneksi, rt: RedTeam):
    temuan = ambil_temuan(conn, temuan_id, rt)
    kunci_proyek(conn, temuan["proyek_id"])
    temuan = ambil_temuan(conn, temuan_id, rt)
    try:
        pastikan_target_boleh(conn, temuan["proyek_id"], temuan["target"])
    except AturanDilanggar as e:
        raise tolak(e) from e
    dikirim = conn.execute(
        """UPDATE temuan SET status = 'dikirim', di_luar_scope = false, terkirim = true
           WHERE id = %s AND status = ANY(%s) RETURNING id""",
        (temuan_id, BISA_DIKIRIM),
    ).fetchone()
    if dikirim is None:
        raise HTTPException(409, "Temuan ini sudah dikirim atau diterima.")
    buka_lagi_proyek(conn, temuan["proyek_id"])
    catat_audit(conn, f"pengguna:{rt['id']}", "kirim_temuan", f"temuan:{temuan_id}")
    conn.commit()  # simpan dan lepas kunci sebelum menunggu AI

    selesai = periksa_temuan_dengan_ai(conn, temuan_id)
    return {"ai_selesai": selesai, "ai_pesan": alasan_ai_gagal(conn, selesai), "temuan": satu_temuan(conn, temuan)}


@router.post("/temuan/{temuan_id}/terima")
def terima_manual(temuan_id: int, conn: Koneksi, tw: TW):
    """Pemeriksaan manual saat AI gagal, atau saat manusia tidak setuju dengan AI. Aturan kode tetap berlaku."""
    temuan = ambil_temuan(conn, temuan_id, tw)
    try:
        terima(conn, temuan_id, ["dikirim", "perlu_perbaikan"])
    except AturanDilanggar as e:
        raise tolak(e) from e
    catat_audit(conn, f"pengguna:{tw['id']}", "terima_temuan", f"temuan:{temuan_id}")
    return satu_temuan(conn, temuan)


@router.post("/temuan/{temuan_id}/kembalikan")
def kembalikan_manual(temuan_id: int, data: Alasan, conn: Koneksi, tw: TW):
    temuan = ambil_temuan(conn, temuan_id, tw)
    try:
        kembalikan(conn, temuan_id, data.alasan, ["dikirim", "diterima", "perlu_perbaikan"], tw["id"])
    except AturanDilanggar as e:
        raise tolak(e) from e
    catat_audit(conn, f"pengguna:{tw['id']}", "kembalikan_temuan", f"temuan:{temuan_id}", {"alasan": data.alasan})
    return satu_temuan(conn, temuan)


def _periksa_file(nama: str, isi: bytes) -> str:
    """Ekstensi yang sah, dicocokkan dengan isi file dan bukan hanya namanya."""
    ekstensi = Path(nama).suffix.lower()
    if ekstensi not in TIPE_EVIDENCE:
        raise HTTPException(422, "Evidence harus berupa PNG, JPG, PDF, atau TXT.")
    if len(isi) > MAKS_EVIDENCE:
        raise HTTPException(413, "Ukuran evidence maksimal 5 MB.")
    if not isi:
        raise HTTPException(422, "File evidence kosong.")
    if ekstensi == ".txt":
        try:
            sah = "\x00" not in isi.decode("utf-8")
        except UnicodeDecodeError:
            sah = False
    else:
        sah = isi.startswith(AWALAN[ekstensi])
    if not sah:
        raise HTTPException(422, f"Isi file tidak sesuai dengan ekstensi {ekstensi}.")
    return ekstensi


def baca_file(file: UploadFile) -> tuple[str, str, bytes]:
    """(nama untuk ditampilkan, nama acak di disk, isi)."""
    nama = "".join(h for h in (file.filename or "").replace("\\", "/").split("/")[-1] if h.isprintable())[-150:]
    isi = file.file.read(MAKS_EVIDENCE + 1)
    return nama, f"{uuid.uuid4().hex}{_periksa_file(nama, isi)}", isi


@router.post("/temuan/{temuan_id}/komentar", status_code=201)
def balas_komentar(temuan_id: int, data: Balasan, conn: Koneksi, pengguna: Pengguna):
    """Tanya jawab di satu temuan. Tidak mengubah status temuan."""
    temuan = ambil_temuan(conn, temuan_id, pengguna)
    conn.execute(
        "INSERT INTO komentar (temuan_id, pengguna_id, isi, jenis) VALUES (%s, %s, %s, 'balasan')",
        (temuan_id, pengguna["id"], data.isi.replace("\x00", "")),
    )
    catat_audit(conn, f"pengguna:{pengguna['id']}", "balas_komentar", f"temuan:{temuan_id}")
    return satu_temuan(conn, temuan)


@router.post("/temuan/{temuan_id}/evidence", status_code=201)
def tambah_evidence(
    temuan_id: int,
    file: UploadFile,
    conn: Koneksi,
    rt: RedTeam,
    keterangan: Annotated[str, Form(max_length=1000)] = "",
):
    temuan = ambil_temuan(conn, temuan_id, rt)
    nama, path, isi = baca_file(file)

    lama = _kunci_untuk_diubah(conn, temuan_id)
    jumlah = conn.execute("SELECT count(*) AS n FROM evidence WHERE temuan_id = %s AND retest_id IS NULL", (temuan_id,)).fetchone()["n"]
    if jumlah >= MAKS_JUMLAH_EVIDENCE:
        raise HTTPException(422, f"Maksimal {MAKS_JUMLAH_EVIDENCE} evidence per temuan.")

    evidence = conn.execute(
        "INSERT INTO evidence (temuan_id, path, nama_file, keterangan) VALUES (%s, %s, %s, %s) RETURNING id",
        (temuan_id, path, nama, keterangan.replace("\x00", "").strip()),
    ).fetchone()
    detail = {"evidence_id": evidence["id"], **_turunkan_status(conn, lama)}
    catat_audit(conn, f"pengguna:{rt['id']}", "tambah_evidence", f"temuan:{temuan_id}", detail)
    config.FOLDER_UPLOAD.mkdir(exist_ok=True)
    (config.FOLDER_UPLOAD / path).write_bytes(isi)
    return satu_temuan(conn, temuan)


@router.get("/evidence/{evidence_id}")
def unduh_evidence(evidence_id: int, conn: Koneksi, pengguna: Pengguna):
    evidence = conn.execute(
        """SELECT e.path, e.nama_file, t.proyek_id FROM evidence e JOIN temuan t ON t.id = e.temuan_id
           WHERE e.id = %s""",
        (evidence_id,),
    ).fetchone()
    if evidence is None:
        raise HTTPException(404, "Evidence tidak ditemukan.")
    try:
        ambil_proyek(conn, evidence["proyek_id"], pengguna)
    except HTTPException:
        raise HTTPException(404, "Evidence tidak ditemukan.") from None
    path = config.FOLDER_UPLOAD / evidence["path"]
    if not path.is_file():
        raise HTTPException(404, "File evidence hilang dari penyimpanan.")
    return FileResponse(
        path,
        media_type=TIPE_EVIDENCE[path.suffix],
        filename=evidence["nama_file"],  # selalu diunduh, tidak ditampilkan di browser
        headers={"X-Content-Type-Options": "nosniff", "Cache-Control": "private, no-store"},
    )


@router.delete("/evidence/{evidence_id}")
def hapus_evidence(evidence_id: int, conn: Koneksi, rt: RedTeam):
    """Bukti awal yang salah unggah. Bukti retest dan bukti di laporan yang diajukan atau disetujui tidak bisa dihapus."""
    evidence = conn.execute("SELECT temuan_id FROM evidence WHERE id = %s", (evidence_id,)).fetchone()
    if evidence is None:
        raise HTTPException(404, "Evidence tidak ditemukan.")
    temuan = ambil_temuan(conn, evidence["temuan_id"], rt)
    kunci_proyek(conn, temuan["proyek_id"])
    lama = _kunci_untuk_diubah(conn, temuan["id"])
    if conn.execute(
        """SELECT 1 FROM laporan_temuan lt JOIN laporan l ON l.id = lt.laporan_id
           WHERE lt.temuan_id = %s AND l.status IN ('diajukan', 'disetujui')
             AND lt.isi->'evidence' @> jsonb_build_array(jsonb_build_object('id', %s::bigint)) LIMIT 1""",
        (temuan["id"], evidence_id),
    ).fetchone():
        raise HTTPException(409, "Evidence ini sudah dipakai di laporan yang diajukan atau disetujui, jadi tidak bisa dihapus.")
    dihapus = conn.execute(
        "DELETE FROM evidence WHERE id = %s AND retest_id IS NULL RETURNING path, nama_file", (evidence_id,)
    ).fetchone()
    if dihapus is None:
        raise HTTPException(409, "Bukti retest tidak bisa dihapus. Catat retest baru kalau ada yang salah.")
    detail = {"evidence_id": evidence_id, "nama_file": dihapus["nama_file"], **_turunkan_status(conn, lama)}
    catat_audit(conn, f"pengguna:{rt['id']}", "hapus_evidence", f"temuan:{temuan['id']}", detail)
    hasil = satu_temuan(conn, temuan)
    conn.commit()  # file baru dibuang setelah penghapusan pasti tersimpan
    (config.FOLDER_UPLOAD / dihapus["path"]).unlink(missing_ok=True)
    return hasil
