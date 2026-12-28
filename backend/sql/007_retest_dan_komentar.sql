-- Hasil retest dicatat per temuan dan tidak bisa diubah; retest berikutnya menjadi catatan baru.
DROP TABLE hasil_retest; -- belum pernah dipakai
CREATE TABLE retest (
    id          bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    temuan_id   bigint NOT NULL REFERENCES temuan (id),
    hasil       text NOT NULL CHECK (hasil IN ('diperbaiki', 'sebagian', 'belum')),
    catatan     text NOT NULL,
    dibuat_oleh bigint NOT NULL REFERENCES pengguna (id),
    dibuat_pada timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX ON retest (temuan_id, id);

-- Terisi: evidence ini milik hasil retest, bukan bukti awal temuan.
ALTER TABLE evidence ADD COLUMN retest_id bigint REFERENCES retest (id);

ALTER TABLE komentar ADD COLUMN jenis text NOT NULL DEFAULT 'alasan' CHECK (jenis IN ('alasan', 'balasan'));

-- Data proyek saat draf dibuat, supaya laporan lama tidak ikut berubah kalau PM mengubah proyek.
ALTER TABLE laporan ADD COLUMN nama_proyek text, ADD COLUMN method text;
UPDATE laporan l SET nama_proyek = p.nama, method = p.method FROM proyek p WHERE p.id = l.proyek_id;
ALTER TABLE laporan ALTER COLUMN nama_proyek SET NOT NULL, ALTER COLUMN method SET NOT NULL;
