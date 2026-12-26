"""Ubah Markdown laporan menjadi DOCX supaya TW bisa melanjutkan di Word."""

import re
from io import BytesIO
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_COLOR_INDEX
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Mm, Pt, RGBColor

from app.markdown_laporan import baca_gambar, blok, gambar_grafik, polos, potong_tebal, ratakan
from app.susun_laporan import PENANDA_KOSONG

LEBAR_ISI = 210 - 2 * 18
_KOSONG = re.compile(rf"({re.escape(PENANDA_KOSONG)}[^\]]*\])")


def _elemen(nama: str, **atribut: str):
    e = OxmlElement(nama)
    for k, v in atribut.items():
        e.set(qn(f"w:{k}"), v)
    return e


def _isi(paragraf, teks: str, tebal: bool = False) -> None:
    """Bagian yang masih harus diisi TW diberi stabilo kuning."""
    for p in _KOSONG.split(teks):
        if p:
            r = paragraf.add_run(p)
            r.bold = tebal or None
            if p.startswith(PENANDA_KOSONG):
                r.font.highlight_color = WD_COLOR_INDEX.YELLOW


def _gaya(d) -> None:
    for nama, ukuran, sebelum, sesudah in (("Normal", 10, 0, 4), ("Heading 1", 13, 14, 6), ("Heading 2", 11, 10, 4),
                                          ("Heading 3", 11, 10, 4), ("Heading 4", 10, 8, 3)):  # fmt: skip
        g = d.styles[nama]
        g.element.get_or_add_rPr().get_or_add_rFonts().attrib.clear()  # font tema mengalahkan font yang dipilih
        g.font.name, g.font.size = "Arial", Pt(ukuran)
        g.paragraph_format.space_before, g.paragraph_format.space_after = Pt(sebelum), Pt(sesudah)
        if nama != "Normal":
            g.font.color.rgb, g.font.bold, g.font.italic = RGBColor(0, 0, 0), True, False
    for bahasa in d.styles.element.iter(qn("w:lang")):
        bahasa.set(qn("w:val"), "id-ID")


def _nomor_halaman(d) -> None:
    p = d.sections[0].footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.add_run("Halaman ")
    p._p.append(_elemen("w:fldSimple", instr="PAGE"))


def _daftar_isi(d, judul: list[tuple[int, str]]) -> None:
    """Field daftar isi Word yang sudah terisi judulnya. Nomor halaman muncul setelah di-update di Word."""
    p = d.add_paragraph()
    p.add_run("DAFTAR ISI").bold = True
    for n, (tingkat, teks) in enumerate(judul):
        p = d.add_paragraph()
        p.paragraph_format.left_indent, p.paragraph_format.space_after = Mm(5 * (tingkat - 1)), Pt(1)
        if n == 0:
            for jenis in ("begin", "separate"):
                p.add_run()._r.append(_elemen("w:fldChar", fldCharType=jenis))
                if jenis == "begin":
                    perintah = _elemen("w:instrText")
                    perintah.text = 'TOC \\o "1-3" \\h \\z \\u'
                    p.add_run()._r.append(perintah)
        p.add_run(teks)
    p.add_run()._r.append(_elemen("w:fldChar", fldCharType="end"))
    d.add_page_break()


def _taruh_gambar(d, data, w: int, h: int) -> None:
    p = d.add_paragraph()
    p.paragraph_format.keep_with_next = True  # jangan terpisah dari keterangannya
    p.add_run().add_picture(data, width=Mm(w * min(LEBAR_ISI / w, 110 / h, 0.3)))


def _tabel(d, tabel: list[list[str]]) -> None:
    baris, lebar = ratakan(tabel)
    t = d.add_table(len(baris), len(lebar), style="Table Grid")
    t.autofit = False
    for k, l in enumerate(lebar):
        t.columns[k].width = Mm(LEBAR_ISI * l / sum(lebar))
    for n, b in enumerate(baris):
        sifat = t.rows[n]._tr.get_or_add_trPr()
        sifat.append(_elemen("w:cantSplit"))
        if n == 0:
            sifat.append(_elemen("w:tblHeader"))
        for k, sel in enumerate(t.rows[n].cells):
            sel.width = t.columns[k].width
            sel.paragraphs[0].paragraph_format.space_after = Pt(2)
            _isi(sel.paragraphs[0], b[k], tebal=n == 0)
            if n == 0:
                sel._tc.get_or_add_tcPr().append(_elemen("w:shd", val="clear", color="auto", fill="EBEBEB"))
    d.add_paragraph().paragraph_format.space_after = Pt(2)


def buat_docx(
    kop: list[str], depan: list[tuple[str, list[list[str]]]], markdown: str, berkas_evidence: dict[int, Path]
) -> bytes:
    """Argumennya sama dengan buat_pdf."""
    d = Document()
    d.core_properties.title, d.core_properties.author, d.core_properties.comments = " - ".join(kop[:2]), "PAKSI", ""
    s = d.sections[0]
    s.page_width, s.page_height = Mm(210), Mm(297)
    s.left_margin = s.right_margin = s.top_margin = s.bottom_margin = Mm(18)
    _gaya(d)
    _nomor_halaman(d)
    for n, baris in enumerate(kop):
        p = d.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = p.add_run(polos(baris))
        r.font.size, r.bold = Pt(11 if n else 17), n == 0
    isi_laporan = list(blok(markdown))
    _daftar_isi(d, [(1, judul) for judul, _ in depan] + [
        (max(b[1] - 1, 1), polos(b[2])) for b in isi_laporan if b[0] == "judul" and b[1] <= 4
    ])  # fmt: skip
    for judul, isi in depan:
        d.add_heading(judul, 1)
        _tabel(d, isi)
    d.add_page_break()

    for jenis, *isi in isi_laporan:
        if jenis == "tabel":
            _tabel(d, isi[0])
        elif jenis == "judul":
            d.add_heading(polos(isi[1]), max(isi[0] - 1, 1))
        elif jenis == "grafik":
            _taruh_gambar(d, *gambar_grafik(isi[0]))
        elif jenis == "gambar":
            gambar = baca_gambar(berkas_evidence.get(isi[0]))
            if gambar is None:
                d.add_paragraph(f"[Gambar {isi[1]} tidak bisa ditampilkan]")
                continue
            _taruh_gambar(d, *gambar)
        elif jenis != "jeda":
            p = d.add_paragraph(style="List Bullet" if jenis == "butir" else None)
            if jenis == "langkah":
                p.paragraph_format.left_indent, p.paragraph_format.first_line_indent = Mm(9), Mm(-5)
            for teks, tebal in potong_tebal(isi[0]):
                _isi(p, teks, tebal)
    keluar = BytesIO()
    d.save(keluar)
    return keluar.getvalue()
