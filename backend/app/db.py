"""Koneksi dan migrasi database. Jalankan migrasi: python -m app.db"""

from collections.abc import Iterator
from pathlib import Path

import psycopg
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb

from app.config import wajib

FOLDER_SQL = Path(__file__).resolve().parents[1] / "sql"


def buka_koneksi(url: str | None = None) -> psycopg.Connection:
    return psycopg.connect(url or wajib("DATABASE_URL"), row_factory=dict_row)


def koneksi_request() -> Iterator[psycopg.Connection]:
    """Dependency FastAPI: satu transaksi per request, rollback kalau ada error."""
    with buka_koneksi() as conn:
        yield conn


def migrasi(conn: psycopg.Connection) -> list[str]:
    """Jalankan file sql/*.sql yang belum pernah dijalankan, berurutan."""
    conn.execute("CREATE TABLE IF NOT EXISTS migrasi (nama text PRIMARY KEY)")
    sudah = {baris["nama"] for baris in conn.execute("SELECT nama FROM migrasi")}
    baru = [f for f in sorted(FOLDER_SQL.glob("*.sql")) if f.name not in sudah]
    for berkas in baru:
        conn.execute(berkas.read_text(encoding="utf-8"))
        conn.execute("INSERT INTO migrasi (nama) VALUES (%s)", (berkas.name,))
    return [f.name for f in baru]


def catat_audit(conn: psycopg.Connection, aktor: str, aksi: str, objek: str, detail: dict | None = None) -> None:
    """aktor: 'ai' atau 'pengguna:<id>'. Jangan masukkan password atau API key ke detail."""
    conn.execute(
        "INSERT INTO audit_log (aktor, aksi, objek, detail) VALUES (%s, %s, %s, %s)",
        (aktor, aksi, objek, Jsonb(detail or {})),
    )


if __name__ == "__main__":
    with buka_koneksi() as koneksi:
        print("Migrasi dijalankan:", migrasi(koneksi) or "tidak ada yang baru")
