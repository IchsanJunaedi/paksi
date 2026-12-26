"""Buat tiga akun demo (dummy). Aman dijalankan berulang. Jalankan: python -m app.seed"""

import psycopg

from app.config import wajib
from app.db import buka_koneksi, migrasi
from app.keamanan import buat_hash

AKUN_DEMO = [
    ("Demo PM", "pm@paksi.test", "pm"),
    ("Demo Red Team", "redteam@paksi.test", "redteam"),
    ("Demo Technical Writer", "tw@paksi.test", "tw"),
]


def seed(conn: psycopg.Connection, password: str) -> None:
    for nama, email, peran in AKUN_DEMO:
        conn.execute(
            """INSERT INTO pengguna (nama, email, password_hash, peran) VALUES (%s, %s, %s, %s)
               ON CONFLICT (email) DO UPDATE SET nama = excluded.nama,
                   password_hash = excluded.password_hash, peran = excluded.peran""",
            (nama, email, buat_hash(password), peran),
        )


if __name__ == "__main__":
    from app.contoh import isi_contoh
    from app.demo import mode_demo

    with buka_koneksi() as koneksi:
        migrasi(koneksi)
        seed(koneksi, wajib("DEMO_PASSWORD"))
        terisi = mode_demo() and isi_contoh(koneksi)
    print("Akun demo siap:", ", ".join(email for _, email, _ in AKUN_DEMO))
    if terisi:
        print("Data contoh karangan sudah diisi.")
