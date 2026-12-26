# PAKSI

Pengelola Agen Keamanan Siber berbasis AI: ruang kerja untuk konsultan pentest.

## Menjalankan

Prasyarat: Docker Desktop, Python 3.11 atau lebih baru, dan Node.js.

Sekali di awal:

```bash
cp .env.example .env    # lalu isi nilainya
python3.11 -m venv backend/.venv
backend/.venv/bin/python -m pip install -r backend/requirements.txt
(cd frontend && npm install)
```

`POSTGRES_PASSWORD` harus sama dengan password di dalam `DATABASE_URL`.

Setiap kali mau memakai:

```bash
./run.sh
```

Skrip ini menyalakan database, menunggu sampai siap, menyiapkan tabel dan akun demo, lalu menyalakan backend
dan frontend. Setelah muncul "PAKSI siap", buka http://localhost:5173.

Tekan Ctrl+C untuk mematikan backend dan frontend. Database tetap menyala; matikan dengan `docker compose stop`.
Data tidak hilang.
