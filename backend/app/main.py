import os

from fastapi import FastAPI
from starlette.middleware.sessions import SessionMiddleware

from app import auth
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
app.include_router(auth.router)
