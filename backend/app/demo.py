"""Masuk cepat akun demo. Hanya aktif kalau MODE_DEMO=true."""

import os
from typing import Literal

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel

from app.auth import DataPengguna, mulai_sesi
from app.keamanan import Koneksi
from app.seed import AKUN_DEMO

router = APIRouter(prefix="/api")


def mode_demo() -> bool:
    return os.getenv("MODE_DEMO", "false").strip().lower() == "true"


class PilihanDemo(BaseModel):
    peran: Literal["pm", "redteam", "tw"]


@router.get("/demo")
def info_demo():
    return {"aktif": mode_demo()}


@router.post("/login-demo", response_model=DataPengguna)
def login_demo(data: PilihanDemo, request: Request, conn: Koneksi):
    if not mode_demo():
        raise HTTPException(404, "Mode demo tidak aktif.")
    email = next(e for _, e, p in AKUN_DEMO if p == data.peran)
    pengguna = conn.execute("SELECT id, nama, email, peran FROM pengguna WHERE email = %s", (email,)).fetchone()
    if pengguna is None or pengguna["peran"] != data.peran:
        raise HTTPException(404, "Akun demo belum dibuat.")
    mulai_sesi(request, conn, pengguna, "login_demo")
    return pengguna
