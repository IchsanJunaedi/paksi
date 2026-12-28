import os

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.staticfiles import StaticFiles
from starlette.middleware.sessions import SessionMiddleware

from app import audit, auth, cvss_skor, demo, laporan, proyek, retest, scope, temuan
from app.config import wajib
from app.kuota import batas_harian
from app.pesan_galat import tangani_validasi

batas_harian()  # gagal di awal kalau AI_BATAS_HARIAN bukan angka
app = FastAPI(title="PAKSI", exception_handlers={RequestValidationError: tangani_validasi})
app.add_middleware(
    SessionMiddleware,
    secret_key=wajib("SESSION_SECRET"),
    session_cookie="paksi_sesi",
    max_age=12 * 60 * 60,
    same_site="lax",
    https_only=os.getenv("COOKIE_SECURE", "false").lower() == "true",
)
for modul in (auth, demo, proyek, scope, cvss_skor, temuan, retest, laporan, audit):
    app.include_router(modul.router)

# Di server, frontend yang sudah dibangun ikut disajikan dari sini. Saat pengembangan dipakai Vite.
if folder_web := os.getenv("FOLDER_WEB"):
    app.mount("/", StaticFiles(directory=folder_web, html=True), name="web")
