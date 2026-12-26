import pytest
from conftest import PASSWORD_TES
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient

from app.db import migrasi
from app.keamanan import pengguna_sekarang, wajib_peran
from app.seed import seed

AKUN = [("pm@paksi.test", "pm"), ("redteam@paksi.test", "redteam"), ("tw@paksi.test", "tw")]


def login(c, email, password=PASSWORD_TES):
    return c.post("/api/login", json={"email": email, "password": password})


@pytest.mark.parametrize("email,peran", AKUN)
def test_akun_demo_bisa_login(klien_http, email, peran):
    r = login(klien_http, email)
    assert r.status_code == 200
    assert r.json()["peran"] == peran
    assert "password_hash" not in r.json()
    assert "httponly" in r.headers["set-cookie"].lower()
    assert klien_http.get("/api/saya").json() == r.json()


@pytest.mark.parametrize(
    "email,password", [("pm@paksi.test", "salah"), ("tidakada@paksi.test", PASSWORD_TES)]
)
def test_login_gagal_pesannya_sama(klien_http, email, password):
    r = login(klien_http, email, password)
    assert r.status_code == 401
    assert r.json()["detail"] == "Email atau password salah."
    assert klien_http.get("/api/saya").status_code == 401


def test_email_tidak_peka_huruf_besar(klien_http):
    assert login(klien_http, " PM@Paksi.test ").status_code == 200


def test_tanpa_login_dan_cookie_palsu_ditolak(klien_http):
    assert klien_http.get("/api/saya").status_code == 401
    r = klien_http.get("/api/saya", headers={"Cookie": "paksi_sesi=eyJwZW5nZ3VuYV9pZCI6IDF9.palsu.palsu"})
    assert r.status_code == 401


def test_logout(klien_http):
    login(klien_http, "pm@paksi.test")
    assert klien_http.post("/api/logout").status_code == 204
    assert klien_http.get("/api/saya").status_code == 401


@pytest.mark.parametrize("peran,status", [("pm", 200), ("redteam", 403), ("tw", 403)])
def test_wajib_peran(peran, status):
    # Belum ada endpoint khusus PM di tahap 1, jadi pemeriksanya diuji lewat aplikasi kecil.
    app = FastAPI()
    app.dependency_overrides[pengguna_sekarang] = lambda: {"id": 1, "peran": peran}

    @app.get("/khusus-pm", dependencies=[Depends(wajib_peran("pm"))])
    def khusus_pm():
        return "ok"

    assert TestClient(app).get("/khusus-pm").status_code == status


def test_login_tercatat_di_audit_tanpa_password(klien_http, conn):
    pengguna_id = login(klien_http, "tw@paksi.test").json()["id"]
    baris = conn.execute("SELECT * FROM audit_log ORDER BY id DESC LIMIT 1").fetchone()
    assert (baris["aktor"], baris["aksi"]) == (f"pengguna:{pengguna_id}", "login")
    assert PASSWORD_TES not in str(baris)


def test_password_disimpan_sebagai_hash(conn):
    semua = [b["password_hash"] for b in conn.execute("SELECT password_hash FROM pengguna")]
    assert len(set(semua)) == 3
    assert all(PASSWORD_TES not in h for h in semua)


def test_migrasi_dan_seed_aman_diulang(conn):
    assert migrasi(conn) == []
    seed(conn, PASSWORD_TES)
    assert conn.execute("SELECT count(*) AS n FROM pengguna").fetchone()["n"] == 3
