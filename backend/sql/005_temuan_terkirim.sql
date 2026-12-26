-- true: isi temuan saat ini sudah dikirim Red Team, jadi TW boleh memakainya di draf laporan walau belum diterima.
-- Kembali false kalau Red Team mengubah isinya atau TW mengembalikannya.
ALTER TABLE temuan ADD COLUMN terkirim boolean NOT NULL DEFAULT false;
UPDATE temuan SET terkirim = true WHERE status IN ('dikirim', 'diterima');
