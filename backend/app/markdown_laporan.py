"""Bentuk Markdown yang dipakai laporan, dibaca sekali untuk PDF dan DOCX. Teks lain dianggap paragraf biasa."""

import re
from collections.abc import Iterator
from io import BytesIO
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

MAKS_PIKSEL = 1600
_GAMBAR = re.compile(r"!\[(.*)\]\(evidence:(\d+)\)")
_GRAFIK = re.compile(r"!\[.*\]\(grafik:(\d{1,4}(?:,\d{1,4}){4})\)")
FOLDER_FONT = Path(__file__).parent / "font"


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
    """('tabel', baris) | ('judul', tingkat 1-5, teks) | ('gambar', evidence_id, nama) | ('grafik', jumlah)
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
        if judul := re.match("(#{1,5}) (.*)", baris):
            yield "judul", len(judul[1]), judul[2].strip()
        elif grafik := _GRAFIK.fullmatch(baris.strip()):
            yield "grafik", [int(n) for n in grafik[1].split(",")]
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


def gambar_grafik(jumlah: list[int]) -> tuple[BytesIO, int, int]:
    """Diagram batang temuan per severity, dari Critical sampai Info."""
    g = Image.new("RGB", (1000, 230), "white")
    d = ImageDraw.Draw(g)
    huruf = ImageFont.truetype(str(FOLDER_FONT / "LiberationSans-Regular.ttf"), 20)
    batang = zip(("Critical", "High", "Medium", "Low", "Info"), ("#96231c", "#d9532c", "#e0a11e", "#2f72b8", "#8a9ba0"), jumlah)
    for i, (nama, warna, n) in enumerate(batang):
        y = 6 + i * 44
        d.text((10, y + 6), nama, font=huruf, fill="#14262b")
        panjang = round(760 * n / max(*jumlah, 1))
        if n:
            d.rectangle((150, y, 150 + panjang, y + 32), fill=warna)
        d.text((162 + panjang, y + 6), str(n), font=huruf, fill="#14262b")
    data = BytesIO()
    g.save(data, "PNG")
    data.seek(0)
    return data, *g.size
