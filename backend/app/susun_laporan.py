"""Susun Markdown laporan pretest mengikuti docs/template/laporan-pretest.md.

Kop dan kendali dokumen tidak disimpan di Markdown: datanya baru lengkap setelah disetujui, jadi disusun saat PDF dibuat.
Teks dari pengguna dan AI selalu lewat aman() atau sel() supaya tidak bisa mengubah susunan laporan.
"""

import re
from datetime import date

SEVERITY = ["critical", "high", "medium", "low", "info"]
PENANDA_KOSONG = "[Diisi Technical Writer:"
NAMA_METHOD = {"black_box": "Black box", "grey_box": "Grey box", "white_box": "White box"}
TEKS_METHOD = {
    "black_box": "Penguji memulai tanpa informasi internal selain daftar target dalam ruang lingkup.",
    "grey_box": "Penguji memulai dengan sebagian informasi atau akses yang diberikan klien.",
    "white_box": "Penguji memulai dengan informasi lengkap tentang sistem yang diberikan klien.",
}
TINGKAT = [
    ("Critical", "Bisa langsung dimanfaatkan dengan dampak sangat besar pada sistem atau data.", "7 hari"),
    ("High", "Dampak besar, atau mudah dimanfaatkan dengan syarat ringan.", "14 hari"),
    ("Medium", "Dampak terbatas, atau perlu syarat tertentu.", "30 hari"),
    ("Low", "Dampak kecil dan sulit dimanfaatkan sendirian.", "90 hari"),
    ("Info", "Bukan kelemahan langsung, tetapi layak diperbaiki.", "Opsional"),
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


def _detail(n: int, t: dict, tindakan: list[str] | None) -> str:
    gambar, bagian = 0, [
        f"### 5.{n} {sel(t['judul'])}",
        f"**ID:** #{t['id']}  |  **Severity:** {t['severity'].capitalize()}",
        f"**Target:** {sel(t['target'])}",
        "**Deskripsi**",
        aman(t["deskripsi"]),
        "**Langkah reproduksi**",
        aman(t["langkah"]),
        "**Evidence**",
    ]
    for e in t["evidence"]:
        nama, keterangan = sel(e["nama_file"]), sel(e["keterangan"])
        if e["nama_file"].lower().endswith((".png", ".jpg", ".jpeg")):
            gambar += 1
            bagian += [f"![{nama}](evidence:{e['id']})", f"Gambar {n}.{gambar}. {keterangan or nama}"]
        else:
            bagian.append(f"- Lampiran: {nama}" + (f" ({keterangan})" if keterangan else ""))
    bagian += ["**Dampak**", aman(t["dampak"]) or "Tidak dicantumkan pada temuan.", "**Rekomendasi**"]
    bagian += [f"- {aman(x)}" for x in tindakan] if tindakan else [kosong("tindakan perbaikan")]
    return "\n".join(bagian)


def susun_pretest(proyek: dict, scope: dict, temuan: list[dict], narasi: dict | None) -> str:
    """temuan sudah terurut. narasi None (AI mati) menghasilkan bagian kosong bertanda untuk diisi TW."""
    n = narasi or {}
    rekomendasi = n.get("rekomendasi", {})
    jumlah = hitung_severity(temuan)
    nomor = {t["id"]: i for i, t in enumerate(temuan, 1)}

    def daftar(jenis: str) -> str:
        isi = [f"- {sel(i['nilai'])} ({i['tipe']})" for i in scope["items"] if i["jenis"] == jenis]
        return "\n".join(isi) or "- Tidak ada yang tertulis di scope."

    return "\n\n".join(
        [
            "## 1. RINGKASAN EKSEKUTIF",
            aman(n["ringkasan"]) if n else kosong("ringkasan 2-4 kalimat untuk pembaca non-teknis"),
            tabel(
                [s.capitalize() for s in SEVERITY] + ["Total"],
                [[str(jumlah[s]) for s in SEVERITY] + [str(len(temuan))]],
            ),
            "## 2. RUANG LINGKUP",
            "\n".join(
                [
                    f"**Metode:** {NAMA_METHOD[proyek['method']]}",
                    f"**Periode pengujian:** {tanggal(scope['periode_mulai'])} sampai {tanggal(scope['periode_selesai'])}"
                    if scope["periode_mulai"] or scope["periode_selesai"]
                    else "**Periode pengujian:** Tidak tertulis di scope",
                    f"**Dasar scope:** versi {scope['nomor_versi']}, disetujui {tanggal(scope['disetujui_pada'])}",
                    "**Target yang diuji:**",
                    daftar("in_scope"),
                    "**Di luar ruang lingkup:**",
                    daftar("dilarang"),
                ]
            ),
            "## 3. METODOLOGI",
            TEKS_METHOD[proyek["method"]]
            + "\nPengujian dilakukan manual oleh Red Team pada target di atas. Setiap temuan diperiksa terhadap scope, "
            "kelengkapan evidence, dan duplikasi sebelum masuk laporan.",
            tabel(["Tingkat", "Arti", "Saran waktu perbaikan"], [list(t) for t in TINGKAT]),
            "## 4. RINGKASAN TEMUAN",
            tabel(
                ["No", "Judul", "Target", "Severity"],
                [[f"5.{nomor[t['id']]}", sel(t["judul"]), sel(t["target"]), t["severity"].capitalize()] for t in temuan],
            ),
            "## 5. DETAIL TEMUAN",
            *[_detail(nomor[t["id"]], t, rekomendasi.get(t["id"], {}).get("tindakan")) for t in temuan],
            "## 6. PRIORITAS PERBAIKAN",
            tabel(
                ["Prioritas", "Temuan", "Tindakan"],
                [
                    [
                        str(i),
                        f"5.{i} {sel(t['judul'])}",
                        sel(rekomendasi[t["id"]]["singkat"]) if t["id"] in rekomendasi else kosong("tindakan singkat"),
                    ]
                    for i, t in enumerate(temuan, 1)
                ],
            ),
            "## 7. KESIMPULAN",
            aman(n["kesimpulan"]) if n else kosong("kesimpulan 2-3 kalimat"),
            "Hasil ini berlaku untuk target, metode, dan periode yang tertulis di laporan ini.",
        ]
    )
