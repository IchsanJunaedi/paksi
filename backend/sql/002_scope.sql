-- Tahap 2: hasil bacaan scope dan penanda temuan di luar scope.

ALTER TABLE scope_versi
    ADD COLUMN method text CHECK (method IN ('black_box', 'grey_box', 'white_box')),
    ADD COLUMN periode_mulai date,
    ADD COLUMN periode_selesai date,
    ADD COLUMN deadline date,
    ADD COLUMN info_kurang jsonb NOT NULL DEFAULT '[]', -- [{bidang, pertanyaan}]
    ADD CHECK (periode_mulai <= periode_selesai);

ALTER TABLE temuan ADD COLUMN di_luar_scope boolean NOT NULL DEFAULT false;
