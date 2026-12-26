"""Ubah Markdown laporan menjadi PDF."""

from pathlib import Path

from fpdf import FPDF
from fpdf.fonts import FontFace

from app.markdown_laporan import baca_gambar, blok, polos, potong_tebal, ratakan

FOLDER_FONT = Path(__file__).parent / "font"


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
        potongan = potong_tebal(baris)
        if not any(tebal for _, tebal in potongan):
            return self.teks("".join(p for p, _ in potongan), masuk=masuk)
        self.set_x(self.l_margin + masuk)
        for p, tebal in potongan:
            self.set_font("Sans", "B" if tebal else "", 10)
            self.write(5, p)
        self.ln(5)

    def judul(self, isi: str, ukuran: float, garis: bool):
        if self.will_page_break(30):
            self.add_page()
        self.ln(3 if garis else 1.5)
        self.teks(polos(isi), ukuran, "B", tinggi=6)
        if garis:
            self.line(self.l_margin, self.get_y(), self.w - self.r_margin, self.get_y())
            self.ln(2)

    def tabel(self, baris: list[list[str]]):
        baris, lebar = ratakan(baris)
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
        isi = baca_gambar(path)
        if isi is None:
            return self.teks(f"[Gambar {nama} tidak bisa ditampilkan]")
        data, w, h = isi
        skala = min(self.epw / w, 110 / h, 0.3)
        lebar, tinggi = w * skala, h * skala
        if self.will_page_break(tinggi + 8):
            self.add_page()
        self.ln(1)
        self.image(data, x=self.l_margin, w=lebar, h=tinggi)
        self.ln(1)


def buat_pdf(kop: list[str], kendali: list[list[str]], markdown: str, berkas_evidence: dict[int, Path]) -> bytes:
    """berkas_evidence hanya berisi evidence milik temuan di laporan ini; id lain tidak pernah dibuka."""
    d = _Dokumen(format="A4")
    d.add_font("Sans", "", FOLDER_FONT / "LiberationSans-Regular.ttf")
    d.add_font("Sans", "B", FOLDER_FONT / "LiberationSans-Bold.ttf")
    d.set_margins(18, 16, 18)
    d.set_auto_page_break(True, 18)
    d.set_title(" - ".join(kop[:2]))
    d.add_page()
    d.teks(polos(kop[0]), 17, "B", "C", 9)
    for baris in kop[1:]:
        d.teks(polos(baris), 11, rata="C")
    d.judul("KENDALI DOKUMEN", 11.5, True)
    d.tabel(kendali)

    for jenis, *isi in blok(markdown):
        if jenis == "tabel":
            d.tabel(isi[0])
        elif jenis == "judul":
            d.judul(isi[0], 11.5, True)
        elif jenis == "subjudul":
            d.judul(isi[0], 10.5, False)
        elif jenis == "gambar":
            d.gambar(berkas_evidence.get(isi[0]), isi[1])
        elif jenis == "butir":
            d.paragraf("\u2022 " + isi[0], masuk=4)
        elif jenis == "langkah":
            d.paragraf(isi[0], masuk=4)
        elif jenis == "paragraf":
            d.paragraf(isi[0])
        else:
            d.ln(1.5)
    return bytes(d.output())
