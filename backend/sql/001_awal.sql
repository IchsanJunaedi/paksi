-- Skema awal, mengikuti docs/03-data-dan-api.md.

CREATE TABLE pengguna (
    id            bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    nama          text NOT NULL,
    email         text NOT NULL UNIQUE CHECK (email = lower(email)),
    password_hash text NOT NULL,
    peran         text NOT NULL CHECK (peran IN ('pm', 'redteam', 'tw'))
);

CREATE TABLE klien (
    id   bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    nama text NOT NULL
);

CREATE TABLE proyek (
    id       bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    klien_id bigint NOT NULL REFERENCES klien (id),
    nama     text NOT NULL,
    method   text CHECK (method IN ('black_box', 'grey_box', 'white_box')),
    deadline date,
    status   text NOT NULL DEFAULT 'draft'
             CHECK (status IN ('draft', 'menunggu_scope', 'berjalan', 'review_laporan', 'selesai'))
);

CREATE TABLE anggota_proyek (
    proyek_id   bigint NOT NULL REFERENCES proyek (id),
    pengguna_id bigint NOT NULL REFERENCES pengguna (id),
    PRIMARY KEY (proyek_id, pengguna_id)
);

CREATE TABLE scope_versi (
    id             bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    proyek_id      bigint NOT NULL REFERENCES proyek (id),
    nomor_versi    integer NOT NULL CHECK (nomor_versi > 0),
    file_asli      text NOT NULL,
    disetujui_oleh bigint REFERENCES pengguna (id),
    disetujui_pada timestamptz,
    UNIQUE (proyek_id, nomor_versi),
    CHECK ((disetujui_oleh IS NULL) = (disetujui_pada IS NULL))
);

CREATE TABLE scope_item (
    id             bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    scope_versi_id bigint NOT NULL REFERENCES scope_versi (id),
    jenis          text NOT NULL CHECK (jenis IN ('in_scope', 'dilarang')),
    tipe           text NOT NULL CHECK (tipe IN ('domain', 'url', 'ip', 'cidr', 'aplikasi', 'aktivitas')),
    nilai          text NOT NULL
);

CREATE TABLE temuan (
    id          bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    proyek_id   bigint NOT NULL REFERENCES proyek (id),
    judul       text NOT NULL,
    target      text NOT NULL,
    deskripsi   text NOT NULL DEFAULT '',
    langkah     text NOT NULL DEFAULT '',
    dampak      text NOT NULL DEFAULT '',
    severity    text CHECK (severity IN ('critical', 'high', 'medium', 'low', 'info')),
    status      text NOT NULL DEFAULT 'draft'
                CHECK (status IN ('draft', 'dikirim', 'perlu_perbaikan', 'diterima')),
    dibuat_oleh bigint NOT NULL REFERENCES pengguna (id)
);

CREATE TABLE evidence (
    id         bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    temuan_id  bigint NOT NULL REFERENCES temuan (id),
    path       text NOT NULL,
    nama_file  text NOT NULL,
    keterangan text NOT NULL DEFAULT ''
);

CREATE TABLE komentar (
    id          bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    temuan_id   bigint NOT NULL REFERENCES temuan (id),
    pengguna_id bigint REFERENCES pengguna (id), -- NULL = ditulis oleh AI
    isi         text NOT NULL,
    dibuat_pada timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE laporan (
    id             bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    proyek_id      bigint NOT NULL REFERENCES proyek (id),
    versi          integer NOT NULL CHECK (versi > 0),
    isi_markdown   text NOT NULL,
    status         text NOT NULL DEFAULT 'draf'
                   CHECK (status IN ('draf', 'diajukan', 'dikembalikan', 'disetujui')),
    disetujui_oleh bigint REFERENCES pengguna (id),
    UNIQUE (proyek_id, versi),
    CHECK ((status = 'disetujui') = (disetujui_oleh IS NOT NULL))
);

CREATE TABLE audit_log (
    id     bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    waktu  timestamptz NOT NULL DEFAULT now(),
    aktor  text NOT NULL CHECK (aktor = 'ai' OR aktor ~ '^pengguna:[0-9]+$'),
    aksi   text NOT NULL,
    objek  text NOT NULL,
    detail jsonb NOT NULL DEFAULT '{}'
);
