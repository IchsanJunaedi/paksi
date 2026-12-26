"""Bentuk Markdown yang dipakai laporan, dibaca sekali untuk PDF dan DOCX. Teks lain dianggap paragraf biasa."""

import re
from collections.abc import Iterator
from io import BytesIO
from pathlib import Path

from PIL import Image

MAKS_PIKSEL = 1600
_GAMBAR = re.compile(r"!\[(.*)\]\(evidence:(\d+)\)")


def polos(teks: str) -> str:
    teks = re.sub(r"\\([\\*#|!])", r"\1", teks)
    return "".join(h if h.isprintable() else " " for h in teks)


def potong_tebal(baris: str) -> list[tuple[str, bool]]:
    return [(polos(p), i % 2 == 1) for i, p in enumerate(re.split(r"(?<!\\)\*\*", baris)) if p]


def _sel(baris: str) -> list[str]:
    return [s.strip() for s in re.split(r"(?<!\\)\|", baris.strip().removeprefix("|").removesuffix("|"))]


def ratakan(tabel: list[list[str]]) -> tuple[list[list[str]], list[int]]:
    """Samakan jumlah kolom tiap baris, dan hitung lebar relatif kolomnya."""
    kolom = len(tabel[0])
    baris = [[polos(s) for s in (b + [""] * kolom)[:kolom]] for b in tabel]
    return baris, [max(10, min(40, max(len(b[k]) for b in baris))) for k in range(kolom)]


def blok(markdown: str) -> Iterator[tuple]:
    """('tabel', baris) | ('judul', teks) | ('subjudul', teks) | ('gambar', evidence_id, nama)
    | ('butir', teks) | ('langkah', teks) | ('paragraf', teks) | ('jeda',)"""
    semua, i = markdown.replace("\r\n", "\n").split("\n"), 0
    while i < len(semua):
        baris = semua[i]
        if baris.startswith("|"):
            isi = []
            while i < len(semua) and semua[i].startswith("|"):
                isi.append(_sel(semua[i]))
                i += 1
            isi = [b for b in isi if not all(re.fullmatch(":?-+:?", s) for s in b)]
            if isi:
                yield "tabel", isi
            continue
        if baris.startswith("### "):
            yield "subjudul", baris[4:]
        elif re.match("##? ", baris):
            yield "judul", baris.lstrip("#").strip()
        elif gambar := _GAMBAR.fullmatch(baris.strip()):
            yield "gambar", int(gambar[2]), polos(gambar[1])
        elif baris.startswith("- "):
            yield "butir", baris[2:]
        elif re.match(r"\d+\. ", baris):
            yield "langkah", baris
        elif baris.strip():
            yield "paragraf", baris
        else:
            yield ("jeda",)
        i += 1


def baca_gambar(path: Path | None) -> tuple[BytesIO, int, int] | None:
    """PNG yang sudah dikecilkan beserta ukurannya. path None: evidence bukan bagian laporan ini."""
    try:
        if path is None:
            return None
        with Image.open(path) as asli:
            g = asli.convert("RGB")
    except (OSError, ValueError, Image.DecompressionBombError):
        return None
    g.thumbnail((MAKS_PIKSEL, MAKS_PIKSEL))
    data = BytesIO()
    g.save(data, "PNG")
    data.seek(0)
    return data, g.width, g.height
