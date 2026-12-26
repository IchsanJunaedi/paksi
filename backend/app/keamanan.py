"""Hash password (scrypt), pengguna dari sesi, dan pemeriksaan peran."""

import hashlib
import hmac
import secrets
from typing import Annotated

import psycopg
from fastapi import Depends, HTTPException, Request

from app.db import koneksi_request

_N, _R, _P = 2**14, 8, 5


def _scrypt(password: str, garam: bytes) -> bytes:
    return hashlib.scrypt(password.encode(), salt=garam, n=_N, r=_R, p=_P, dklen=32)


def buat_hash(password: str) -> str:
    garam = secrets.token_bytes(16)
    return f"{garam.hex()}${_scrypt(password, garam).hex()}"


def cek_password(password: str, tersimpan: str) -> bool:
    garam, hasil = tersimpan.split("$")
    return hmac.compare_digest(_scrypt(password, bytes.fromhex(garam)), bytes.fromhex(hasil))


# Dipakai saat email tidak terdaftar, supaya waktu respons tidak membocorkan email mana yang ada.
HASH_PALSU = buat_hash(secrets.token_hex(16))

Koneksi = Annotated[psycopg.Connection, Depends(koneksi_request)]


def pengguna_sekarang(request: Request, conn: Koneksi) -> dict:
    pengguna_id = request.session.get("pengguna_id")
    pengguna = None
    if pengguna_id is not None:
        # Peran selalu dibaca dari database, bukan dari cookie.
        pengguna = conn.execute(
            "SELECT id, nama, email, peran FROM pengguna WHERE id = %s", (pengguna_id,)
        ).fetchone()
    if pengguna is None:
        raise HTTPException(401, "Silakan login dulu.")
    return pengguna


Pengguna = Annotated[dict, Depends(pengguna_sekarang)]


def wajib_peran(*peran: str):
    """Dependency: tolak (403) kalau peran pengguna tidak termasuk yang diizinkan."""

    def periksa(pengguna: Pengguna) -> dict:
        if pengguna["peran"] not in peran:
            raise HTTPException(403, "Peran Anda tidak punya akses ke aksi ini.")
        return pengguna

    return periksa
