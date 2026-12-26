# PAKSI: aturan kerja untuk coding agent

PAKSI (Pengelola Agen Keamanan Siber berbasis AI) adalah ruang kerja untuk konsultan pentest.
Deadline lomba: 6 Januari 2027, 23:59 WIB.

## Baca dulu, berurutan
1. docs/01-produk.md
2. docs/02-alur-dan-aturan.md
3. docs/03-data-dan-api.md
4. docs/04-agen-ai.md
5. docs/05-rencana-kerja.md

## Cara kerja
- Sumber kebenaran adalah folder docs. Kalau sesuatu tidak tertulis atau saling bertentangan, TANYA, jangan menebak.
- Jangan menambah fitur di luar docs/01-produk.md.
- Kerjakan satu tahap dari docs/05-rencana-kerja.md, jalankan tes, laporkan, lalu tunggu persetujuan.
- Jangan bilang "sudah jalan" tanpa bukti: sebutkan perintah yang dijalankan dan hasilnya.
- Jangan mengarang nama library, parameter, atau nama model. Cek dokumentasi atau kode terpasang.
- Kalau dokumen perlu diubah, usulkan dulu.

## Stack
- Backend: Python 3.11+, FastAPI, psycopg 3, PostgreSQL 17 (Docker), pytest
- Frontend: React, Vite, TypeScript
- AI: DeepSeek lewat API kompatibel OpenAI, tool calling, tanpa framework agent
- File evidence: folder lokal `uploads/`

## Keamanan
- API key dan password hanya di .env, tidak pernah di git atau log.
- Semua data dummy. Dilarang memakai nama klien, temuan, atau template asli kantor.
- Aplikasi ini TIDAK melakukan scan, exploit, atau request ke target mana pun.
