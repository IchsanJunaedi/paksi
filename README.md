# PAKSI

Pengelola Agen Keamanan Siber berbasis AI: ruang kerja untuk konsultan pentest, dari scope sampai laporan final.

PAKSI tidak melakukan scan, exploit, atau permintaan apa pun ke target. Semua data contoh di repo ini karangan.

## Fitur utama

| Peran | Yang bisa dilakukan |
|---|---|
| PM | Membuat proyek, menulis scope bebas yang dipilah AI lalu disetujui, mengatur tim, memantau deadline dan temuan yang sudah Closed, menyetujui laporan, melihat jejak audit |
| Red Team | Mengirim temuan ke aset di dalam scope dengan CVSS 4.0 dan bukti, melengkapi temuan yang dikembalikan, mencatat hasil retest |
| Technical Writer | Memeriksa temuan, menyusun laporan pretest, retest, dan final dengan bantuan AI, mengunduh DOCX |

Yang dijaga oleh kode, bukan oleh AI: target di luar scope ditolak, scope dan laporan hanya bisa disetujui PM, severity
dihitung dari CVSS, dan setiap aksi manusia maupun AI tercatat. Kalau AI mati, semua pekerjaan tetap bisa dilakukan manual.

## Teknologi

- Backend: Python 3.11, FastAPI, psycopg 3, PostgreSQL 17
- Frontend: React, TypeScript, Vite
- AI: DeepSeek lewat API kompatibel OpenAI, dengan tool calling tanpa framework agent
- Laporan: python-docx untuk DOCX, fpdf2 untuk PDF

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

## Mode demo dan batas AI

Diatur di `.env`; jalankan ulang `./run.sh` setelah mengubahnya.

- `MODE_DEMO=true` menampilkan tombol masuk cepat untuk akun PM, Red Team, dan Technical Writer, dan mengisi data contoh
  karangan kalau database belum punya proyek. Siapa pun yang membuka alamatnya bisa masuk, jadi jangan dipakai untuk data nyata.
- `AI_BATAS_HARIAN` membatasi jumlah permintaan ke model per hari (WIB) untuk seluruh aplikasi. Kalau habis, semua
  pekerjaan tetap bisa dilakukan manual.

## Environment variables

| Nama | Isi |
|---|---|
| `DATABASE_URL`, `POSTGRES_PASSWORD` | Koneksi dan password PostgreSQL |
| `SESSION_SECRET` | Teks acak panjang untuk menandatangani sesi login, misalnya dari `openssl rand -hex 32` |
| `DEMO_PASSWORD` | Password ketiga akun demo |
| `LLM_BASE_URL`, `LLM_API_KEY`, `LLM_MODEL` | Penyedia dan model AI. Tanpa key, AI mati dan pekerjaan dilakukan manual |
| `AI_BATAS_HARIAN` | Batas permintaan ke model per hari |
| `MODE_DEMO` | `true` untuk tombol masuk cepat dan data contoh |
| `COOKIE_SECURE` | `true` kalau dibuka lewat HTTPS |

## Akun demo

`pm@paksi.test`, `redteam@paksi.test`, dan `tw@paksi.test`. Password-nya nilai `DEMO_PASSWORD`.

## Cara pakai

1. PM membuat proyek dan menulis scope: root, endpoint, larangan, dan periode. AI memilahnya, PM menyetujui dan memilih tim.
2. Red Team mengirim temuan dengan bukti. AI memeriksa scope, kelengkapan, dan duplikat.
3. TW memeriksa temuan, membuat laporan pretest, mengisi bagian bertanda `[Diisi Technical Writer: ...]`, lalu mengajukannya.
4. PM menyetujui, lalu PDF bisa diunduh.
5. Setelah klien memperbaiki, Red Team mencatat hasil retest. TW membuat laporan retest atau final.

## Tes

```bash
cd backend && .venv/bin/python -m pytest              # tanpa AI asli
cd backend && .venv/bin/python -m pytest -m model_asli # memanggil model sungguhan
```

## Menjalankan di server

Butuh Docker dan alamat HTTPS. Isi `POSTGRES_PASSWORD`, `SESSION_SECRET`, `DEMO_PASSWORD`, dan `LLM_*` di `.env` pada server, lalu:

```bash
docker compose -f docker-compose.deploy.yml up -d --build
```

Aplikasi berjalan di `127.0.0.1:8080` (ubah lewat `PORT_APP`). Arahkan proxy HTTPS seperti Caddy ke alamat itu.
Database dan evidence disimpan di volume Docker, jadi tidak hilang saat aplikasi diperbarui.

## Lisensi

Belum ditentukan. Font Plus Jakarta Sans dan Liberation Sans memakai SIL Open Font License.
