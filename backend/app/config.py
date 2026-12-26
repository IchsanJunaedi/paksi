"""Konfigurasi dari environment. File .env ada di akar repo."""

import os
from pathlib import Path

from dotenv import load_dotenv

AKAR_REPO = Path(__file__).resolve().parents[2]
load_dotenv(AKAR_REPO / ".env")
FOLDER_UPLOAD = AKAR_REPO / "uploads"


def wajib(nama: str) -> str:
    nilai = os.getenv(nama, "").strip()
    if not nilai:
        raise RuntimeError(f"{nama} belum diisi. Lihat .env.example.")
    return nilai
