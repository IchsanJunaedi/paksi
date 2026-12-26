"""Tes memakai database terpisah (paksi_test) di server yang sama, dibuat ulang tiap sesi tes."""

import os

import psycopg
import pytest
from psycopg.conninfo import make_conninfo

from app.config import wajib

URL_UTAMA = wajib("DATABASE_URL")
os.environ["DATABASE_URL"] = make_conninfo(URL_UTAMA, dbname="paksi_test")
os.environ["SESSION_SECRET"] = "rahasia-khusus-tes"
os.environ["COOKIE_SECURE"] = "false"

from app.db import buka_koneksi, migrasi  # noqa: E402
from app.seed import seed  # noqa: E402

PASSWORD_TES = "password-khusus-tes"


@pytest.fixture(scope="session", autouse=True)
def database():
    with psycopg.connect(URL_UTAMA, autocommit=True) as admin:
        admin.execute("DROP DATABASE IF EXISTS paksi_test WITH (FORCE)")
        admin.execute("CREATE DATABASE paksi_test")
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
