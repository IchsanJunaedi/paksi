from typing import Literal

import psycopg
from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field

from app.db import catat_audit
from app.keamanan import HASH_PALSU, Koneksi, Pengguna, cek_password

router = APIRouter(prefix="/api")


class DataLogin(BaseModel):
    email: str = Field(max_length=254)
    password: str = Field(max_length=200)


class DataPengguna(BaseModel):
    id: int
    nama: str
    email: str
    peran: Literal["pm", "redteam", "tw"]


def mulai_sesi(request: Request, conn: psycopg.Connection, pengguna: dict, aksi: str) -> None:
    request.session.clear()
    request.session["pengguna_id"] = pengguna["id"]
    catat_audit(conn, f"pengguna:{pengguna['id']}", aksi, f"pengguna:{pengguna['id']}")


@router.post("/login", response_model=DataPengguna)
def login(data: DataLogin, request: Request, conn: Koneksi):
    pengguna = conn.execute(
        "SELECT id, nama, email, peran, password_hash FROM pengguna WHERE email = %s",
        (data.email.strip().lower(),),
    ).fetchone()
    cocok = cek_password(data.password, pengguna["password_hash"] if pengguna else HASH_PALSU)
    if pengguna is None or not cocok:
        raise HTTPException(401, "Email atau password salah.")
    mulai_sesi(request, conn, pengguna, "login")
    return pengguna


@router.post("/logout", status_code=204)
def logout(request: Request) -> None:
    request.session.clear()


@router.get("/saya", response_model=DataPengguna)
def saya(pengguna: Pengguna):
    return pengguna
