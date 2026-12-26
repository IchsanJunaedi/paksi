"""Skor CVSS 4.0 dari metrik dasar. Dihitung kode, bukan AI."""

import re

from cvss import CVSS4
from fastapi import APIRouter
from pydantic import BaseModel, field_validator

from app.keamanan import Pengguna

router = APIRouter(prefix="/api")
POLA = re.compile(
    r"CVSS:4\.0/AV:[NALP]/AC:[LH]/AT:[NP]/PR:[NLH]/UI:[NPA]/VC:[HLN]/VI:[HLN]/VA:[HLN]/SC:[HLN]/SI:[HLN]/SA:[HLN]"
)


def periksa_vektor(vektor: str) -> str:
    if not POLA.fullmatch(vektor):
        raise ValueError("Vektor CVSS harus berisi kesebelas metrik dasar CVSS 4.0.")
    return vektor


def hitung(vektor: str) -> tuple[float, str]:
    """(skor, severity). Skor 0 menjadi info."""
    c = CVSS4(vektor)
    return float(c.base_score), {"None": "info"}.get(c.severity, c.severity.lower())


class Vektor(BaseModel):
    vektor: str

    _sah = field_validator("vektor")(periksa_vektor)


@router.post("/cvss")
def hitung_cvss(data: Vektor, _: Pengguna):
    skor, severity = hitung(data.vektor)
    return {"skor": skor, "severity": severity}
