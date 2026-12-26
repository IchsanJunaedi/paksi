"""Susun Markdown laporan pretest mengikuti docs/template/laporan-pretest.md.

Kop dan kendali dokumen tidak disimpan di Markdown: datanya baru lengkap setelah disetujui, jadi disusun saat PDF dibuat.
Teks dari pengguna dan AI selalu lewat aman() atau sel() supaya tidak bisa mengubah susunan laporan.
"""

import re
from datetime import date

from app.cvss_skor import hitung

SEVERITY = ["critical", "high", "medium", "low", "info"]
PENANDA_KOSONG = "[Diisi Technical Writer:"
NAMA_METHOD = {"black_box": "Black box", "grey_box": "Grey box", "white_box": "White box"}
TEKS_METHOD = {
    "black_box": "Penguji memulai tanpa informasi internal selain daftar target dalam ruang lingkup.",
    "grey_box": "Penguji memulai dengan sebagian informasi atau akses yang diberikan klien.",
    "white_box": "Penguji memulai dengan informasi lengkap tentang sistem yang diberikan klien.",
}
TINGKAT = [
    ("Critical", "9.0 - 10.0", "Bisa langsung dimanfaatkan dengan dampak sangat besar pada sistem atau data.", "7 hari"),
    ("High", "7.0 - 8.9", "Dampak besar, atau mudah dimanfaatkan dengan syarat ringan.", "14 hari"),
    ("Medium", "4.0 - 6.9", "Dampak terbatas, atau perlu syarat tertentu.", "30 hari"),
    ("Low", "0.1 - 3.9", "Dampak kecil dan sulit dimanfaatkan sendirian.", "90 hari"),
    ("Info", "0.0", "Bukan kelemahan langsung, tetapi layak diperbaiki.", "Opsional"),
]
_BULAN = (
    "Januari Februari Maret April Mei Juni Juli Agustus September Oktober November Desember"
).split()


def tanggal(t: date | None) -> str:
    return f"{t.day} {_BULAN[t.month - 1]} {t.year}" if t else "Tidak tertulis"


def aman(teks: str) -> str:
    teks = teks.replace("\r\n", "\n").replace("\r", "\n").replace("\t", "    ")
    teks = teks.replace("\\", "\\\\").replace("**", r"\*\*")
    return re.sub(r"(?m)^([#!|])", r"\\\1", teks)


def sel(teks: str) -> str:
    return " ".join(teks.replace("\\", "\\\\").replace("**", r"\*\*").replace("|", r"\|").split())


def tabel(judul: list[str], baris: list[list[str]]) -> str:
    semua = [judul, ["---"] * len(judul), *baris]
    return "\n".join("| " + " | ".join(b) + " |" for b in semua)


def kosong(petunjuk: str) -> str:
    return f"{PENANDA_KOSONG} {petunjuk}]"


def hitung_severity(temuan: list[dict]) -> dict[str, int]:
    return {s: sum(t["severity"] == s for t in temuan) for s in SEVERITY}


BELUM_DIISI = "Belum diisi Red Team."

def tingkat(t: dict) -> str:
    return t["severity"].capitalize() if t["severity"] else "Belum ditentukan"


def _detail(n: int, t: dict, tindakan: list[str] | None, dikirim: date | None) -> str:
    gambar, bukti = 0, []
    for e in t["evidence"]:
        nama, keterangan = sel(e["nama_file"]), sel(e["keterangan"])
        if e["nama_file"].lower().endswith((".png", ".jpg", ".jpeg")):
            gambar += 1
            bukti += [f"![{nama}](evidence:{e['id']})", f"Gambar {n}.{gambar}. {keterangan or nama}"]
        else:
            bukti.append(f"- Lampiran: {nama}" + (f" ({keterangan})" if keterangan else ""))
    if t["saran"]:
        rekomendasi = aman(t["saran"])
    else:
        rekomendasi = "\n".join(f"- {aman(x)}" for x in tindakan) if tindakan else kosong("tindakan perbaikan")
    skor = str(hitung(t["cvss_vektor"])[0]) if t["cvss_vektor"] else "Belum dihitung"
    return "\n\n".join(
        [
            f"#### 2.1.{n} {sel(t['judul'])}",
            tabel(
                ["Keterangan", "Isi"],
                [
                    ["ID", f"#{t['id']}"],
                    ["Kategori OWASP", kosong("kategori OWASP Top 10")],
                    ["Tingkat risiko", tingkat(t)],
                    ["Skor CVSS 4.0", skor],
                    ["Vektor CVSS", t["cvss_vektor"] or "Belum dihitung"],
                    ["Tanggal dilaporkan", tanggal(dikirim)],
                    ["Status", "Open"],
                ],
            ),
            "##### Deskripsi",
            aman(t["deskripsi"]) or BELUM_DIISI,
            "##### Endpoint Terdampak",
            f"- {sel(t['target'])}",
            "##### Narasi Pengujian",
            aman(t["langkah"]) or BELUM_DIISI,
            "\n".join(bukti) or "Belum ada evidence dari Red Team.",
            "##### Dampak",
            aman(t["dampak"]) or "Tidak dicantumkan pada temuan.",
            "##### Rekomendasi",
            rekomendasi,
            "##### Referensi",
            kosong("tautan atau nama acuan"),
            "##### Verifikasi",
            "Belum diuji ulang.",
        ]
    )


def _aspek(temuan: list[dict], metrik: str) -> str:
    """Temuan yang berdampak pada satu aspek CIA, dibaca dari vektor CVSS."""
    if any(not t["cvss_vektor"] for t in temuan):
        return kosong("dampak pada aspek ini")
    kena = [f"2.1.{n}" for n, t in enumerate(temuan, 1) if f"/{metrik}:N" not in t["cvss_vektor"]]
    return f"Terdampak oleh temuan {', '.join(kena)}." if kena else "Tidak ada temuan yang berdampak pada aspek ini."


def susun_pretest(
    proyek: dict, scope: dict, temuan: list[dict], narasi: dict | None, dikirim: dict[int, date] | None = None
) -> str:
    """temuan sudah terurut. narasi None (AI mati) menghasilkan bagian kosong bertanda untuk diisi TW."""
    n, dikirim = narasi or {}, dikirim or {}
    rekomendasi = n.get("rekomendasi", {})
    jumlah = hitung_severity(temuan)

    def daftar(jenis: str) -> str:
        isi = [f"- {sel(i['nilai'])} ({i['tipe']})" for i in scope["items"] if i["jenis"] == jenis]
        return "\n".join(isi) or "- Tidak ada yang tertulis di scope."

    return "\n\n".join(
        [
            "## 1. RINGKASAN EKSEKUTIF",
            aman(n["ringkasan"]) if n else kosong("ringkasan 2-4 kalimat untuk pembaca non-teknis"),
            "### 1.1 Ruang Lingkup Pekerjaan",
            "\n".join(
                [
                    f"**Metode:** {NAMA_METHOD[proyek['method']]}",
                    f"**Dasar scope:** versi {scope['nomor_versi']}, disetujui {tanggal(scope['disetujui_pada'])}",
                    "**Target yang diuji:**",
                    daftar("in_scope"),
                    "**Di luar ruang lingkup:**",
                    daftar("dilarang"),
                ]
            ),
            "### 1.2 Lokasi dan Jadwal Pekerjaan",
            tabel(
                ["Kegiatan", "Mulai", "Selesai", "Lokasi"],
                [["Pengujian", tanggal(scope["periode_mulai"]), tanggal(scope["periode_selesai"]), kosong("lokasi pengujian")]],
            ),
            "### 1.3 Penilaian Tingkat Risiko",
            tabel(["Tingkat", "Skor CVSS 4.0", "Arti", "Saran waktu perbaikan"], [list(t) for t in TINGKAT]),
            "### 1.4 Standar dan Acuan",
            TEKS_METHOD[proyek["method"]] + " Pengujian dilakukan manual oleh Red Team.",
            "- CVSS 4.0 untuk menghitung tingkat risiko\n- " + kosong("standar pengujian yang dipakai"),
            "### 1.5 Ringkasan Temuan",
            tabel(
                [s.capitalize() for s in SEVERITY] + ["Total"],
                [[str(jumlah[s]) for s in SEVERITY] + [str(len(temuan))]],
            ),
            f"![Grafik temuan menurut severity](grafik:{','.join(str(jumlah[s]) for s in SEVERITY)})",
            tabel(
                ["No", "Judul", "Target", "Severity", "Status"],
                [[f"2.1.{i}", sel(t["judul"]), sel(t["target"]), tingkat(t), "Open"] for i, t in enumerate(temuan, 1)],
            ),
            "## 2. DETAIL TEKNIS TEMUAN",
            "### 2.1 Detail Temuan",
            *[
                _detail(i, t, rekomendasi.get(t["id"], {}).get("tindakan"), dikirim.get(t["id"]))
                for i, t in enumerate(temuan, 1)
            ],
            "## 3. REKOMENDASI",
            tabel(
                ["Prioritas", "Temuan", "Tindakan"],
                [
                    [
                        str(i),
                        f"2.1.{i} {sel(t['judul'])}",
                        sel(rekomendasi[t["id"]]["singkat"]) if t["id"] in rekomendasi else kosong("tindakan singkat"),
                    ]
                    for i, t in enumerate(temuan, 1)
                ],
            ),
            "## 4. KESIMPULAN",
            aman(n["kesimpulan"]) if n else kosong("kesimpulan 2-3 kalimat"),
            "Hasil ini berlaku untuk target, metode, dan periode yang tertulis di laporan ini.",
            tabel(
                ["Aspek", "Hasil"],
                [[nama, _aspek(temuan, m)] for nama, m in (("Kerahasiaan", "VC"), ("Integritas", "VI"), ("Ketersediaan", "VA"))],
            ),
        ]
    )
