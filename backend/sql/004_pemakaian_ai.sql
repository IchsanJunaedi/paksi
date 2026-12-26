-- Tahap 5: penghitung panggilan AI per hari (WIB).
CREATE TABLE pemakaian_ai (
    tanggal date PRIMARY KEY,
    jumlah  integer NOT NULL CHECK (jumlah >= 0)
);
CREATE INDEX audit_log_objek ON audit_log (objek);
