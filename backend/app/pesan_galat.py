"""Pesan validasi dalam bahasa Indonesia."""

from fastapi import Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

NAMA = {
    "items": "item scope", "nilai": "nilai", "deadline": "deadline", "method": "metode", "judul": "judul",
    "target": "target", "alasan": "alasan", "nama": "nama", "email": "email", "password": "password",
    "isi_markdown": "isi laporan", "periode_mulai": "periode mulai", "periode_selesai": "periode selesai",
    "langkah": "langkah reproduksi", "klien_id": "klien", "file": "file", "severity": "severity", "cvss_vektor": "CVSS",
    "saran": "saran perbaikan", "hasil": "hasil retest", "catatan": "catatan", "isi": "komentar", "dampak": "dampak", "deskripsi": "deskripsi",
}  # fmt: skip


def _satu(g: dict) -> str:
    kolom = next((NAMA[str(b)] for b in reversed(g["loc"]) if str(b) in NAMA), "data")
    ctx = g.get("ctx", {})
    match g["type"]:
        case "value_error":
            return g["msg"].removeprefix("Value error, ")
        case "missing":
            return f"Kolom {kolom} wajib diisi."
        case "string_too_short" if ctx.get("min_length") == 1:
            return f"Kolom {kolom} wajib diisi."
        case "string_too_short":
            return f"Kolom {kolom} minimal {ctx['min_length']} karakter."
        case "string_too_long":
            return f"Kolom {kolom} maksimal {ctx['max_length']} karakter."
        case t if t.startswith("date"):
            return f"Tanggal pada kolom {kolom} tidak sah."
        case _:
            return f"Isi kolom {kolom} tidak sah."


async def tangani_validasi(_: Request, e: RequestValidationError) -> JSONResponse:
    return JSONResponse({"detail": " ".join(dict.fromkeys(_satu(g) for g in e.errors()))}, 422)
