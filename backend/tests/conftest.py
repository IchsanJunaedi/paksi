"""Tes memakai database terpisah (paksi_test) di server yang sama, dibuat ulang tiap sesi tes."""

import os

import psycopg
import pytest
from psycopg.conninfo import make_conninfo

from app.config import wajib

URL_UTAMA = wajib("DATABASE_URL")
NAMA_DB = os.getenv("DB_TES", "paksi_test")  # beda nama supaya beberapa proses tes bisa jalan bersamaan
assert NAMA_DB.startswith("paksi_test") and NAMA_DB.isidentifier()
os.environ["DATABASE_URL"] = make_conninfo(URL_UTAMA, dbname=NAMA_DB)
os.environ["SESSION_SECRET"] = "rahasia-khusus-tes"
os.environ["COOKIE_SECURE"] = "false"
os.environ["MODE_DEMO"] = "false"
os.environ["AI_BATAS_HARIAN"] = "100000"

from app.db import buka_koneksi, migrasi  # noqa: E402
from app.seed import seed  # noqa: E402

PASSWORD_TES = "password-khusus-tes"


@pytest.fixture(scope="session", autouse=True)
def database():
    with psycopg.connect(URL_UTAMA, autocommit=True) as admin:
        admin.execute(f"DROP DATABASE IF EXISTS {NAMA_DB} WITH (FORCE)")
        admin.execute(f"CREATE DATABASE {NAMA_DB}")
    with buka_koneksi() as conn:
        migrasi(conn)
        seed(conn, PASSWORD_TES)


@pytest.fixture
def conn():
    with buka_koneksi() as koneksi:
        yield koneksi


@pytest.fixture
def klien_http():
    from fastapi.testclient import TestClient

    from app.main import app

    with TestClient(app) as c:
        yield c


@pytest.fixture(autouse=True)
def terisolasi(request, monkeypatch, tmp_path):
    """Evidence tes tidak masuk uploads/, dan tes biasa tidak pernah memanggil model asli."""
    monkeypatch.setattr("app.config.FOLDER_UPLOAD", tmp_path / "uploads")
    if not request.node.get_closest_marker("model_asli"):

        def mati():
            raise RuntimeError("LLM dimatikan di tes ini")

        monkeypatch.setattr("app.agen.klien_llm", mati)
