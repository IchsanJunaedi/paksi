"""Susun Markdown laporan pretest, retest, dan final mengikuti docs/template/.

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
NAMA_HASIL = {"diperbaiki": "Diperbaiki", "sebagian": "Sebagian", "belum": "Belum diperbaiki"}


def terbuka(t: dict) -> bool:
    """Temuan baru dianggap selesai kalau retest terakhirnya menyatakan sudah diperbaiki."""
    return not t.get("retest") or t["retest"]["hasil"] != "diperbaiki"


def status_temuan(t: dict) -> str:
    return "Open" if terbuka(t) else "Closed"


def hasil_retest(t: dict) -> str:
    return NAMA_HASIL[t["retest"]["hasil"]] if t.get("retest") else "Belum diuji ulang"


def tingkat(t: dict) -> str:
    return t["severity"].capitalize() if t["severity"] else "Belum ditentukan"


def _bukti(n: int, daftar: list[dict], gambar: int = 0) -> tuple[list[str], int]:
    """(baris Markdown, nomor gambar terakhir)."""
    bukti = []
    for e in daftar:
        nama, keterangan = sel(e["nama_file"]), sel(e["keterangan"])
        if e["nama_file"].lower().endswith((".png", ".jpg", ".jpeg")):
            gambar += 1
            bukti += [f"![{nama}](evidence:{e['id']})", f"Gambar {n}.{gambar}. {keterangan or nama}"]
        else:
            bukti.append(f"- Lampiran: {nama}" + (f" ({keterangan})" if keterangan else ""))
    return bukti, gambar


def _detail(n: int, t: dict, tindakan: list[str] | None, dikirim: date | None, ditemukan: str | None) -> str:
    """ditemukan: 'Pretest' atau 'Retest' kalau laporan ini punya acuan pretest."""
    bukti, gambar = _bukti(n, t["evidence"])
    if t.get("retest"):
        r = t["retest"]
        bukti_retest, _ = _bukti(n, r["evidence"], gambar)
        verifikasi = [
            f"**Hasil retest:** {hasil_retest(t)}, {tanggal(date.fromisoformat(r['tanggal']))}",
            aman(r["catatan"]),
            "\n".join(bukti_retest),
        ]
    else:
        verifikasi = ["Belum diuji ulang."]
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
                    *([["Ditemukan saat", ditemukan]] if ditemukan else []),
                    ["Status", status_temuan(t)],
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
            *[v for v in verifikasi if v],
        ]
    )


def _aspek(temuan: list[dict], metrik: str) -> str:
    """Temuan terbuka yang berdampak pada satu aspek CIA, dibaca dari vektor CVSS."""
    if any(terbuka(t) and not t["cvss_vektor"] for t in temuan):
        return kosong("dampak pada aspek ini")
    kena = [f"2.1.{n}" for n, t in enumerate(temuan, 1) if terbuka(t) and f"/{metrik}:N" not in t["cvss_vektor"]]
    return f"Terdampak oleh temuan {', '.join(kena)}." if kena else "Tidak ada temuan terbuka yang berdampak pada aspek ini."


def _status_perbaikan(temuan: list[dict]) -> str:
    kolom = ["diperbaiki", "sebagian", "belum", None]
    baris = []
    for nama, isi in [*((s.capitalize(), [t for t in temuan if t["severity"] == s]) for s in SEVERITY), ("Total", temuan)]:
        hasil = [t["retest"]["hasil"] if t.get("retest") else None for t in isi]
        baris.append([nama, str(len(isi)), *(str(hasil.count(k)) for k in kolom)])
    return tabel(["Severity", "Ditemukan", *NAMA_HASIL.values(), "Belum diuji ulang"], baris)


def _ringkasan_temuan(temuan: list[dict], acuan: dict | None) -> list[str]:
    grafik = lambda isi: "![Grafik temuan menurut severity](grafik:{})".format(  # noqa: E731
        ",".join(str(n) for n in hitung_severity(isi).values())
    )
    diuji = [t["retest"]["tanggal"] for t in temuan if t.get("retest")]
    if not diuji:
        jumlah = hitung_severity(temuan)
        return [
            tabel([s.capitalize() for s in SEVERITY] + ["Total"], [[str(n) for n in jumlah.values()] + [str(len(temuan))]]),
            grafik(temuan),
            tabel(
                ["No", "Judul", "Target", "Severity", "Status"],
                [[f"2.1.{i}", sel(t["judul"]), sel(t["target"]), tingkat(t), "Open"] for i, t in enumerate(temuan, 1)],
            ),
        ]
    info = [f"**Acuan:** Laporan Pretest versi {acuan['versi']}, disetujui {tanggal(acuan['tanggal'])}"] if acuan else []
    return [
        "\n".join([*info, f"**Retest terakhir:** {tanggal(date.fromisoformat(max(diuji)))}"]),
        _status_perbaikan(temuan),
        "Temuan yang masih terbuka menurut severity:",
        grafik([t for t in temuan if terbuka(t)]),
        tabel(
            ["No", "Judul", "Target", "Severity", "Hasil retest", "Status"],
            [
                [f"2.1.{i}", sel(t["judul"]), sel(t["target"]), tingkat(t), hasil_retest(t), status_temuan(t)]
                for i, t in enumerate(temuan, 1)
            ],
        ),
    ]


def susun_laporan(
    proyek: dict,
    scope: dict,
    temuan: list[dict],
    narasi: dict | None,
    dikirim: dict[int, date] | None = None,
    acuan: dict | None = None,
) -> str:
    """temuan sudah terurut; retest dan final membawa kunci 'retest'. acuan: pretest yang disetujui (versi, tanggal,
    temuan_ids). narasi None (AI mati) menghasilkan bagian kosong bertanda untuk diisi TW."""
    n, dikirim = narasi or {}, dikirim or {}
    rekomendasi = n.get("rekomendasi", {})
    diuji = sorted(t["retest"]["tanggal"] for t in temuan if t.get("retest"))
    masih_terbuka = [(i, t) for i, t in enumerate(temuan, 1) if terbuka(t)]
    ditemukan = lambda t: ("Pretest" if t["id"] in acuan["temuan_ids"] else "Retest (temuan baru)") if acuan else None  # noqa: E731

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
                [["Pengujian", tanggal(scope["periode_mulai"]), tanggal(scope["periode_selesai"]), kosong("lokasi pengujian")]]
                + ([["Retest", *(tanggal(date.fromisoformat(d)) for d in (diuji[0], diuji[-1])), kosong("lokasi retest")]] if diuji else []),
            ),
            "### 1.3 Penilaian Tingkat Risiko",
            tabel(["Tingkat", "Skor CVSS 4.0", "Arti", "Saran waktu perbaikan"], [list(t) for t in TINGKAT]),
            "### 1.4 Standar dan Acuan",
            TEKS_METHOD[proyek["method"]] + " Pengujian dilakukan manual oleh Red Team.",
            "- CVSS 4.0 untuk menghitung tingkat risiko\n- " + kosong("standar pengujian yang dipakai"),
            "### 1.5 Ringkasan Temuan",
            *_ringkasan_temuan(temuan, acuan),
            "## 2. DETAIL TEKNIS TEMUAN",
            "### 2.1 Detail Temuan",
            *[
                _detail(i, t, rekomendasi.get(t["id"], {}).get("tindakan"), dikirim.get(t["id"]), ditemukan(t))
                for i, t in enumerate(temuan, 1)
            ],
            "## 3. REKOMENDASI",
            tabel(
                ["Prioritas", "Temuan", "Tindakan"],
                [
                    [
                        str(urut),
                        f"2.1.{i} {sel(t['judul'])}",
                        sel(rekomendasi[t["id"]]["singkat"]) if t["id"] in rekomendasi else kosong("tindakan singkat"),
                    ]
                    for urut, (i, t) in enumerate(masih_terbuka, 1)
                ],
            )
            if masih_terbuka
            else "Tidak ada temuan terbuka dari ruang lingkup ini.",
            "## 4. KESIMPULAN",
            aman(n["kesimpulan"]) if n else kosong("kesimpulan 2-3 kalimat"),
            "Hasil ini berlaku untuk target, metode, dan periode yang tertulis di laporan ini.",
            tabel(
                ["Aspek", "Hasil"],
                [[nama, _aspek(temuan, m)] for nama, m in (("Kerahasiaan", "VC"), ("Integritas", "VI"), ("Ketersediaan", "VA"))],
            ),
        ]
    )
