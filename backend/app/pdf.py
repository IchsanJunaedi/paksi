"""Ubah Markdown laporan menjadi PDF."""

from pathlib import Path

from fpdf import FPDF
from fpdf.fonts import FontFace

from app.markdown_laporan import FOLDER_FONT, baca_gambar, blok, gambar_grafik, polos, potong_tebal, ratakan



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

    def judul(self, isi: str, tingkat: int):
        ukuran, garis = {1: 11.5, 2: 11.5, 3: 10.5, 4: 10.5}.get(tingkat, 10), tingkat <= 2
        if self.will_page_break(30):
            self.add_page()
        self.ln(3 if garis else 1.5)
        if tingkat <= 4:
            self.start_section(polos(isi), max(tingkat - 2, 0), strict=False)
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
        self.taruh_gambar(*isi)

    def taruh_gambar(self, data, w: int, h: int):
        skala = min(self.epw / w, 110 / h, 0.3)
        lebar, tinggi = w * skala, h * skala
        if self.will_page_break(tinggi + 8):
            self.add_page()
        self.ln(1)
        self.image(data, x=self.l_margin, w=lebar, h=tinggi)
        self.ln(1)


def _daftar_isi(d: _Dokumen, bagian) -> None:
    d.teks("DAFTAR ISI", 13, "B", tinggi=9)
    for b in bagian:
        d.set_font("Sans", "" if b.level else "B", 10)
        d.set_x(d.l_margin + 5 * b.level)
        nama = b.name
        while d.get_string_width(nama) > d.epw - 5 * b.level - 16:
            nama = nama.removesuffix("...")[:-1] + "..."
        d.cell(d.epw - 5 * b.level - 14, 6, nama)
        d.cell(14, 6, str(b.page_number), align="R", new_x="LMARGIN", new_y="NEXT")


def buat_pdf(kop: list[str], depan: list[tuple[str, list[list[str]]]], markdown: str, berkas_evidence: dict[int, Path]) -> bytes:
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
    d.ln(6)
    d.insert_toc_placeholder(_daftar_isi, allow_extra_pages=True)
    for judul, isi in depan:
        d.judul(judul, 2)
        d.tabel(isi)
    if depan:
        d.add_page()

    for jenis, *isi in blok(markdown):
        if jenis == "tabel":
            d.tabel(isi[0])
        elif jenis == "judul":
            d.judul(isi[1], isi[0])
        elif jenis == "grafik":
            d.taruh_gambar(*gambar_grafik(isi[0]))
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
