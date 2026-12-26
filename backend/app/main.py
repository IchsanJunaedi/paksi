import os

from fastapi import FastAPI
from starlette.middleware.sessions import SessionMiddleware

from app import auth, laporan, proyek, scope, temuan
from app.config import wajib

app = FastAPI(title="PAKSI")
app.add_middleware(
    SessionMiddleware,
    secret_key=wajib("SESSION_SECRET"),
    session_cookie="paksi_sesi",
    max_age=12 * 60 * 60,
    same_site="lax",
    https_only=os.getenv("COOKIE_SECURE", "false").lower() == "true",
)
for modul in (auth, proyek, scope, temuan, laporan):
    app.include_router(modul.router)
