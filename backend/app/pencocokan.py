"""Pencocokan target dengan scope. Dipaksa oleh kode, bukan oleh AI.

In-scope dicocokkan ketat: subdomain hanya ikut kalau ditulis sebagai *.domain.
Larangan dicocokkan longgar (subdomain, semua port, http maupun https) dan selalu menang.
"""

import ipaddress
import posixpath
import re
from dataclasses import dataclass
from urllib.parse import unquote, urlsplit

PORT_BAWAAN = {"http": 80, "https": 443}
_LABEL = r"[a-z0-9_]([a-z0-9_-]{0,61}[a-z0-9_])?"
_HOST = re.compile(rf"{_LABEL}(\.{_LABEL})*")


@dataclass(frozen=True)
class Alamat:
    host: str
    jaringan: ipaddress.IPv4Network | ipaddress.IPv6Network | None
    skema: str | None
    port: int | None
    path: str


def _jaringan(teks: str):
    try:
        return ipaddress.ip_network(teks)
    except ValueError:
        return None


def urai(teks: str) -> Alamat | None:
    """Uraikan URL, host, IP, atau CIDR. None kalau bukan alamat yang sah."""
    teks = teks.strip()
    if not teks or re.search(r"[\s\\\x00-\x1f]", teks):
        return None
    jaringan = _jaringan(teks)
    if jaringan:
        return Alamat(str(jaringan), jaringan, None, None, "/")
    try:
        bagian = urlsplit(teks if "://" in teks else f"//{teks}")
        host = (bagian.hostname or "").rstrip(".").encode("idna").decode().lower()
        port = bagian.port
    except (ValueError, UnicodeError):
        return None
    skema = bagian.scheme or None
    if skema not in (None, "http", "https"):
        return None
    jaringan = _jaringan(host)
    if not jaringan and not _HOST.fullmatch(host):
        return None
    path = posixpath.normpath("/" + unquote(bagian.path).lstrip("/"))
    return Alamat(host, jaringan, skema, port or PORT_BAWAAN.get(skema), path)


def periksa_item(tipe: str, nilai: str) -> str | None:
    """Pesan kesalahan kalau nilai tidak sesuai tipenya, None kalau sah."""
    alamat = urai(nilai)
    if tipe == "url" and not (alamat and alamat.skema):
        return f"'{nilai}' bukan URL http/https yang sah."
    if tipe == "domain":
        polos = urai(nilai.removeprefix("*."))
        if not polos or polos.jaringan or polos.skema or polos.port or polos.path != "/" or "/" in nilai:
            return f"'{nilai}' bukan domain yang sah."
    if tipe in ("ip", "cidr"):
        jaringan = _jaringan(nilai.strip())
        if not jaringan or (tipe == "ip") == ("/" in nilai):
            return f"'{nilai}' bukan {tipe.upper()} yang sah."
    return None


def _di_bawah(path: str, induk: str) -> bool:
    return induk == "/" or path == induk or path.startswith(induk + "/")


def _cocok(target: str, item: dict) -> bool:
    larangan, tipe, nilai = item["jenis"] == "dilarang", item["tipe"], item["nilai"].strip()
    if tipe == "aktivitas":
        return False  # aktivitas bukan target; tidak bisa dicocokkan dengan alamat
    if tipe == "aplikasi":
        return target.strip().casefold() == nilai.casefold()
    t = urai(target)
    if t is None:
        return False
    if tipe in ("ip", "cidr"):
        jaringan = _jaringan(nilai)
        if not jaringan or not t.jaringan or jaringan.version != t.jaringan.version:
            return False
        return t.jaringan.overlaps(jaringan) if larangan else t.jaringan.subnet_of(jaringan)
    if tipe == "domain":
        induk = nilai.lower().rstrip(".")
        if induk.startswith("*."):
            return t.host.endswith(induk[1:]) or (larangan and t.host == induk[2:])
        return t.host == induk or (larangan and t.host.endswith("." + induk))
    i = urai(nilai)
    if i is None or i.host != t.host:
        return False
    if larangan:
        port_khusus = i.port not in PORT_BAWAAN.values()
        if port_khusus and t.port is not None and t.port != i.port:
            return False
        return _di_bawah(t.path.lower(), i.path.lower())
    if t.skema and t.skema != i.skema or t.port and t.port != i.port:
        return False
    return _di_bawah(t.path, i.path)


def cek_target(target: str, items: list[dict]) -> tuple[bool, str, list[dict]]:
    """(boleh, alasan, aturan scope yang menentukan). Larangan diperiksa lebih dulu."""
    for item in items:
        if item["jenis"] == "dilarang" and _cocok(target, item):
            return False, f"Target termasuk daftar larangan: {item['nilai']}.", [item]
    in_scope = [i for i in items if i["jenis"] == "in_scope"]
    for item in in_scope:
        if _cocok(target, item):
            return True, f"Target cocok dengan scope: {item['nilai']}.", [item]

    t = urai(target)
    if t:
        alamat = [(i, urai(i["nilai"].removeprefix("*."))) for i in in_scope if i["tipe"] in ("url", "domain")]
        sama = [i for i, a in alamat if a and a.host == t.host]
        if sama:
            return False, "Host ada di scope, tetapi skema, port, path, atau pola domainnya tidak sesuai.", sama
        induk = [i for i, a in alamat if a and t.host.endswith("." + a.host)]
        if induk:
            return False, "Subdomain tidak otomatis ikut scope, kecuali ditulis sebagai *.domain.", induk
    return False, "Target tidak ada di daftar yang boleh diuji.", in_scope
