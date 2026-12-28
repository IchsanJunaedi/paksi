"""Aturan temuan yang dipaksa kode. Dipakai oleh endpoint manusia dan oleh tool AI."""

import psycopg

from app.pencocokan import cek_target
from app.proyek import ambil_scope


class AturanDilanggar(Exception):
    def __init__(self, pesan: str, aturan: list[dict] | None = None, versi: int | None = None):
        super().__init__(pesan)
        self.pesan, self.aturan, self.versi = pesan, aturan or [], versi


def kunci_proyek(conn: psycopg.Connection, proyek_id: int) -> None:
    """Persetujuan scope dan keputusan temuan pada satu proyek berjalan bergantian."""
    conn.execute("SELECT 1 FROM proyek WHERE id = %s FOR UPDATE", (proyek_id,))


def buka_lagi_proyek(conn: psycopg.Connection, proyek_id: int) -> None:
    """Ada temuan atau hasil retest baru setelah laporan disetujui, jadi masih ada laporan yang harus dibuat."""
    conn.execute("UPDATE proyek SET status = 'berjalan' WHERE id = %s AND status = 'selesai'", (proyek_id,))


def pastikan_target_boleh(conn: psycopg.Connection, proyek_id: int, target: str) -> None:
    scope = ambil_scope(conn, proyek_id, disetujui=True)
    if scope is None:
        raise AturanDilanggar("Temuan hanya bisa dibuat setelah scope disetujui.")
    boleh, alasan, aturan = cek_target(target, scope["items"])
    if not boleh:
        raise AturanDilanggar(alasan, aturan, scope["nomor_versi"])


def terima(conn: psycopg.Connection, temuan_id: int, dari_status: list[str]) -> None:
    temuan = conn.execute("SELECT proyek_id FROM temuan WHERE id = %s", (temuan_id,)).fetchone()
    kunci_proyek(conn, temuan["proyek_id"])
    t = conn.execute("SELECT * FROM temuan WHERE id = %s FOR UPDATE", (temuan_id,)).fetchone()
    if t["status"] not in dari_status:
        raise AturanDilanggar(f"Temuan berstatus {t['status']} tidak bisa diterima.")
    pastikan_target_boleh(conn, t["proyek_id"], t["target"])
    if not conn.execute("SELECT 1 FROM evidence WHERE temuan_id = %s AND retest_id IS NULL LIMIT 1", (temuan_id,)).fetchone():
        raise AturanDilanggar("Temuan tanpa evidence tidak bisa diterima.")
    kosong = [k for k in ("deskripsi", "langkah", "severity") if not (t[k] or "").strip()]
    if kosong:
        raise AturanDilanggar(f"Belum diisi: {', '.join(kosong)}.")
    conn.execute("UPDATE temuan SET status = 'diterima', di_luar_scope = false, terkirim = true WHERE id = %s", (temuan_id,))


def kembalikan(
    conn: psycopg.Connection, temuan_id: int, alasan: str, dari_status: list[str], pengguna_id: int | None
) -> None:
    """pengguna_id None berarti dikembalikan oleh AI: hanya catatan, TW tetap boleh memakai temuannya di draf.
    Kalau TW yang mengembalikan, temuan keluar dari draf sampai dikirim ulang."""
    diubah = conn.execute(
        """UPDATE temuan SET status = 'perlu_perbaikan', terkirim = terkirim AND %s
           WHERE id = %s AND status = ANY(%s) AND (status <> 'perlu_perbaikan' OR terkirim) RETURNING id""",
        (pengguna_id is None, temuan_id, dari_status),
    ).fetchone()
    if diubah is None:
        raise AturanDilanggar("Status temuan sudah berubah, jadi tidak bisa dikembalikan.")
    conn.execute(
        "INSERT INTO komentar (temuan_id, pengguna_id, isi) VALUES (%s, %s, %s)", (temuan_id, pengguna_id, alasan)
    )
