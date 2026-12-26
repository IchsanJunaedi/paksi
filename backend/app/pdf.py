"""Ubah Markdown laporan menjadi PDF. Hanya mengenal bentuk yang dipakai template; teks lain dicetak apa adanya."""

import re
from io import BytesIO
from pathlib import Path

from fpdf import FPDF
from fpdf.fonts import FontFace
from PIL import Image

FOLDER_FONT = Path(__file__).parent / "font"
MAKS_PIKSEL = 1600
_GAMBAR = re.compile(r"!\[(.*)\]\(evidence:(\d+)\)")


def _polos(teks: str) -> str:
    teks = re.sub(r"\\([\\*#|!])", r"\1", teks)
    return "".join(h if h.isprintable() else " " for h in teks)


class _Dokumen(FPDF):
    def footer(self):
        self.set_y(-13)
        self.set_font("Sans", "", 8)
        self.set_text_color(90)
        self.cell(0, 5, f"Halaman {self.page_no()} dari {{nb}}", align="C")
        self.set_text_color(0)

    def teks(self, isi: str, ukuran: float = 10, gaya: str = "", rata: str = "L", tinggi: float = 5, masuk: float = 0):
        self.set_font("Sans", gaya, ukuran)
        self.set_x(self.l_margin + masuk)
        self.multi_cell(0, tinggi, isi, align=rata, new_x="LMARGIN", new_y="NEXT")

    def paragraf(self, baris: str, masuk: float = 0):
        potongan = re.split(r"(?<!\\)\*\*", baris)
        if len(potongan) == 1:
            return self.teks(_polos(baris), masuk=masuk)
        self.set_x(self.l_margin + masuk)
        for i, p in enumerate(potongan):
            self.set_font("Sans", "B" if i % 2 else "", 10)
            self.write(5, _polos(p))
        self.ln(5)

    def judul(self, isi: str, ukuran: float, garis: bool):
        if self.will_page_break(30):
            self.add_page()
        self.ln(3 if garis else 1.5)
        self.teks(_polos(isi), ukuran, "B", tinggi=6)
        if garis:
            self.line(self.l_margin, self.get_y(), self.w - self.r_margin, self.get_y())
            self.ln(2)

    def tabel(self, baris: list[list[str]]):
        kolom = len(baris[0])
        baris = [[_polos(s) for s in (b + [""] * kolom)[:kolom]] for b in baris]
        lebar = [max(10, min(40, max(len(b[k]) for b in baris))) for k in range(kolom)]
        self.set_font("Sans", "", 9)
        with self.table(
            baris,
            col_widths=lebar,
            line_height=5,
            padding=1,
            text_align="LEFT",
            headings_style=FontFace(emphasis="BOLD", fill_color=(235, 235, 235)),
        ):
            pass
        self.ln(2)

    def gambar(self, path: Path | None, nama: str):
        """path None: evidence bukan bagian laporan ini."""
        try:
            if path is None:
                raise OSError
            with Image.open(path) as asli:
                g = asli.convert("RGB")
        except (OSError, ValueError, Image.DecompressionBombError):
            return self.teks(f"[Gambar {nama} tidak bisa ditampilkan]")
        g.thumbnail((MAKS_PIKSEL, MAKS_PIKSEL))
        data = BytesIO()
        g.save(data, "PNG")
        skala = min(self.epw / g.width, 110 / g.height, 0.3)
        lebar, tinggi = g.width * skala, g.height * skala
        if self.will_page_break(tinggi + 8):
            self.add_page()
        self.ln(1)
        self.image(data, x=self.l_margin, w=lebar, h=tinggi)
        self.ln(1)


def _sel(baris: str) -> list[str]:
    return [s.strip() for s in re.split(r"(?<!\\)\|", baris.strip().removeprefix("|").removesuffix("|"))]


def buat_pdf(kop: list[str], kendali: list[list[str]], markdown: str, berkas_evidence: dict[int, Path]) -> bytes:
    """berkas_evidence hanya berisi evidence milik temuan di laporan ini; id lain tidak pernah dibuka."""
    d = _Dokumen(format="A4")
    d.add_font("Sans", "", FOLDER_FONT / "LiberationSans-Regular.ttf")
    d.add_font("Sans", "B", FOLDER_FONT / "LiberationSans-Bold.ttf")
    d.set_margins(18, 16, 18)
    d.set_auto_page_break(True, 18)
    d.set_title(" - ".join(kop[:2]))
    d.add_page()
    d.teks(_polos(kop[0]), 17, "B", "C", 9)
    for baris in kop[1:]:
        d.teks(_polos(baris), 11, rata="C")
    d.judul("KENDALI DOKUMEN", 11.5, True)
    d.tabel(kendali)

    semua, i = markdown.replace("\r\n", "\n").split("\n"), 0
    while i < len(semua):
        baris = semua[i]
        gambar = _GAMBAR.fullmatch(baris.strip())
        if baris.startswith("|"):
            isi = []
            while i < len(semua) and semua[i].startswith("|"):
                isi.append(_sel(semua[i]))
                i += 1
            isi = [b for b in isi if not all(re.fullmatch(":?-+:?", s) for s in b)]
            if isi:
                d.tabel(isi)
            continue
        if baris.startswith("### "):
            d.judul(baris[4:], 10.5, False)
        elif re.match("##? ", baris):
            d.judul(baris.lstrip("#").strip(), 11.5, True)
        elif gambar:
            d.gambar(berkas_evidence.get(int(gambar[2])), _polos(gambar[1]))
        elif baris.startswith("- "):
            d.paragraf("\u2022 " + baris[2:], masuk=4)
        elif re.match(r"\d+\. ", baris):
            d.paragraf(baris, masuk=4)
        elif baris.strip():
            d.paragraf(baris)
        else:
            d.ln(1.5)
        i += 1
    return bytes(d.output())
