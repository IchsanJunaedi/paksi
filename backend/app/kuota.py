"""Batas panggilan AI per hari untuk seluruh aplikasi. Satu panggilan = satu permintaan ke model."""

import os
from datetime import date, datetime
from zoneinfo import ZoneInfo

import psycopg

WIB = ZoneInfo("Asia/Jakarta")


class KuotaHabis(RuntimeError):
    pass


def hari_ini() -> date:
    return datetime.now(WIB).date()


def batas_harian() -> int:
    return int(os.getenv("AI_BATAS_HARIAN") or 200)


def pakai_satu(conn: psycopg.Connection) -> None:
    """Tambah hitungan secara atomik, jadi permintaan bersamaan tidak bisa melewati batas."""
    batas = batas_harian()
    baris = None
    if batas > 0:
        baris = conn.execute(
            """INSERT INTO pemakaian_ai AS p (tanggal, jumlah) VALUES (%s, 1)
               ON CONFLICT (tanggal) DO UPDATE SET jumlah = p.jumlah + 1 WHERE p.jumlah < %s RETURNING jumlah""",
            (hari_ini(), batas),
        ).fetchone()
    conn.commit()
    if baris is None:
        raise KuotaHabis("Batas panggilan AI hari ini sudah tercapai.")


def terpakai(conn: psycopg.Connection) -> int:
    baris = conn.execute("SELECT jumlah FROM pemakaian_ai WHERE tanggal = %s", (hari_ini(),)).fetchone()
    return baris["jumlah"] if baris else 0


def alasan_ai_gagal(conn: psycopg.Connection, berhasil: bool) -> str | None:
    if berhasil:
        return None
    if terpakai(conn) >= batas_harian():
        return "Batas panggilan AI hari ini sudah tercapai. AI bisa dipakai lagi besok."
    return "AI tidak berhasil menyelesaikan tugas ini."
