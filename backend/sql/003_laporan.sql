-- Tahap 4: jenis laporan, salinan temuan per laporan, dan tempat untuk hasil retest.

ALTER TABLE laporan
    ADD COLUMN jenis text NOT NULL DEFAULT 'pretest' CHECK (jenis IN ('pretest', 'retest', 'final')),
    ADD COLUMN laporan_acuan_id bigint REFERENCES laporan (id),
    ADD COLUMN scope_versi_id bigint NOT NULL REFERENCES scope_versi (id),
    ADD COLUMN alasan_kembali text,
    ADD COLUMN disetujui_pada timestamptz,
    DROP CONSTRAINT laporan_proyek_id_versi_key,
    ADD UNIQUE (proyek_id, jenis, versi),
    ADD CHECK ((disetujui_oleh IS NULL) = (disetujui_pada IS NULL));

CREATE TABLE laporan_temuan (
    laporan_id bigint NOT NULL REFERENCES laporan (id),
    temuan_id  bigint NOT NULL REFERENCES temuan (id),
    isi        jsonb NOT NULL, -- salinan temuan saat draf dibuat
    PRIMARY KEY (laporan_id, temuan_id)
);

-- Disiapkan untuk retest dan final; belum dipakai di MVP.
CREATE TABLE hasil_retest (
    laporan_id bigint NOT NULL REFERENCES laporan (id),
    temuan_id  bigint NOT NULL REFERENCES temuan (id),
    hasil      text NOT NULL CHECK (hasil IN ('diperbaiki', 'sebagian', 'belum')),
    catatan    text NOT NULL DEFAULT '',
    PRIMARY KEY (laporan_id, temuan_id)
);
