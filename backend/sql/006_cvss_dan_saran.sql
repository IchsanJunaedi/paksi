ALTER TABLE temuan
    ADD COLUMN cvss_vektor text, -- metrik dasar CVSS 4.0; kalau diisi, severity dihitung dari sini
    ADD COLUMN saran text NOT NULL DEFAULT '';
-- Salinan temuan di laporan lama disamakan bentuknya supaya tidak dianggap berubah.
UPDATE laporan_temuan SET isi = isi || '{"cvss_vektor": null, "saran": ""}';
