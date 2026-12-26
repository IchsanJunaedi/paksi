import pytest

from app.pencocokan import cek_target, periksa_item


def s(tipe, nilai, jenis="in_scope"):
    return {"jenis": jenis, "tipe": tipe, "nilai": nilai}


SCOPE = [
    s("url", "https://shop.contoh.test"),
    s("url", "https://api.contoh.test/v1"),
    s("domain", "*.lab.contoh.test"),
    s("ip", "203.0.113.10"),
    s("cidr", "198.51.100.0/24"),
    s("aplikasi", "Toko Mobile"),
    s("url", "https://shop.contoh.test/admin", "dilarang"),
    s("domain", "rahasia.lab.contoh.test", "dilarang"),
    s("ip", "198.51.100.7", "dilarang"),
    s("aktivitas", "Social engineering", "dilarang"),
]


@pytest.mark.parametrize(
    "target,boleh",
    [
        ("https://shop.contoh.test/login?x=1", True),
        ("shop.contoh.test", True),
        ("HTTPS://SHOP.contoh.test.", True),
        ("http://shop.contoh.test", False),
        ("https://shop.contoh.test:8443", False),
        ("https://shop.contoh.test.jahat.test", False),
        ("https://shop.contoh.test@jahat.test/", False),
        ("https://lain.contoh.test", False),
        ("https://api.contoh.test/v1/user", True),
        ("https://api.contoh.test/v10", False),
        ("https://api.contoh.test/v1/../v2", False),
        ("https://a.lab.contoh.test", True),
        ("lab.contoh.test", False),
        ("203.0.113.10", True),
        ("https://203.0.113.10/x", True),
        ("203.0.113.11", False),
        ("198.51.100.20", True),
        ("198.51.0.0/16", False),
        ("toko mobile", True),
        # larangan menang
        ("https://shop.contoh.test/admin/x", False),
        ("https://shop.contoh.test/a/%2e%2e/ADMIN", False),
        ("https://x.rahasia.lab.contoh.test", False),
        ("198.51.100.7", False),
        ("198.51.100.0/24", False),
        ("", False),
        ("https://shop.contoh.test \\x", False),
    ],
)
def test_cek_target(target, boleh):
    assert cek_target(target, SCOPE)[0] is boleh


@pytest.mark.parametrize(
    "tipe,nilai,sah",
    [
        ("url", "https://a.test/x", True), ("url", "a.test", False), ("url", "ftp://a.test", False),
        ("domain", "*.a.test", True), ("domain", "https://a.test", False), ("domain", "10.0.0.1", False),
        ("ip", "10.0.0.1", True), ("ip", "10.0.0.0/8", False), ("cidr", "10.0.0.0/8", True), ("cidr", "10.0.0.1", False),
        ("aktivitas", "Serangan DoS", True),
    ],
)
def test_periksa_item(tipe, nilai, sah):
    assert (periksa_item(tipe, nilai) is None) is sah
