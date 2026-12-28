#!/usr/bin/env bash
# Menyalakan database, backend, dan frontend PAKSI. Ctrl+C mematikan backend dan frontend.
set -u
cd "$(dirname "$0")" || exit 1

PORT_API=8000
PORT_WEB=5173
PY=backend/.venv/bin/python
PID_API=""
PID_WEB=""

gagal() {
  printf '\nGAGAL: %s\n' "$1" >&2
  shift
  for baris in "$@"; do printf '  %s\n' "$baris" >&2; done
  exit 1
}

berhenti() {
  trap - EXIT
  trap '' INT TERM
  if [ -n "$PID_API$PID_WEB" ]; then
    printf '\nMematikan backend dan frontend...\n'
    kill $PID_API $PID_WEB 2>/dev/null
    wait $PID_API $PID_WEB 2>/dev/null
    echo "Selesai. Database tetap menyala; matikan dengan: docker compose stop"
  fi
  exit "$1"
}
trap 'berhenti $?' EXIT
trap 'berhenti 0' INT TERM

tunggu() { # nama, pid, url
  local i
  for i in $(seq 60); do
    kill -0 "$2" 2>/dev/null || gagal "$1 berhenti saat dinyalakan. Lihat pesan di atas."
    curl -fsS -o /dev/null --max-time 2 "$3" 2>/dev/null && return
    sleep 0.5
  done
  gagal "$1 tidak merespons di $3 setelah 30 detik."
}

# --- Pemeriksaan ---
[ -f .env ] || gagal "File .env belum ada." "Jalankan: cp .env.example .env" "Lalu isi password, SESSION_SECRET, DEMO_PASSWORD, dan LLM_API_KEY."
for nama in DATABASE_URL POSTGRES_PASSWORD SESSION_SECRET DEMO_PASSWORD; do
  grep -Eq "^$nama=.+" .env || gagal "$nama di .env belum diisi." "Lihat contohnya di .env.example."
done
grep -Eq '^LLM_API_KEY=.+' .env || echo "Peringatan: LLM_API_KEY kosong. Fitur AI tidak jalan, tetapi pekerjaan tetap bisa dilakukan manual."

command -v docker >/dev/null || gagal "Docker belum terpasang." "Pasang Docker Desktop, lalu jalankan lagi ./run.sh"
docker info >/dev/null 2>&1 || gagal "Docker belum menyala." "Buka Docker Desktop, tunggu sampai siap, lalu jalankan lagi ./run.sh"

[ -x "$PY" ] && "$PY" -c 'import fastapi, uvicorn, psycopg, openai, multipart, fpdf, docx, PIL, cvss' 2>/dev/null ||
  gagal "Dependensi backend belum terpasang." "python3.11 -m venv backend/.venv" "backend/.venv/bin/python -m pip install -r backend/requirements.txt"
command -v node >/dev/null || gagal "Node.js belum terpasang."
[ -x frontend/node_modules/.bin/vite ] || gagal "Dependensi frontend belum terpasang." "cd frontend && npm install"

for port in $PORT_API $PORT_WEB; do
  if lsof -nP -iTCP:"$port" -sTCP:LISTEN >/dev/null 2>&1; then
    gagal "Port $port sedang dipakai program lain." "Cek dengan: lsof -nP -iTCP:$port -sTCP:LISTEN"
  fi
done

# --- Menyalakan ---
echo "Menyalakan database..."
docker compose up -d --wait --wait-timeout 90 || gagal "Database tidak siap." "Lihat log: docker compose logs db"

echo "Menyiapkan tabel dan akun demo..."
(cd backend && .venv/bin/python -m app.seed) || gagal "Tabel atau akun demo gagal disiapkan. Lihat pesan di atas."

echo "Menyalakan backend dan frontend..."
(cd backend && exec .venv/bin/python -m uvicorn app.main:app --port $PORT_API) &
PID_API=$!
(cd frontend && exec node_modules/.bin/vite --port $PORT_WEB --strictPort) &
PID_WEB=$!
tunggu Backend "$PID_API" "http://127.0.0.1:$PORT_API/openapi.json"
tunggu Frontend "$PID_WEB" "http://localhost:$PORT_WEB/"

cat <<INFO

PAKSI siap. Buka: http://localhost:$PORT_WEB
Akun demo: pm@paksi.test, redteam@paksi.test, tw@paksi.test
Password:  nilai DEMO_PASSWORD di .env
Tekan Ctrl+C untuk berhenti.

INFO

while kill -0 "$PID_API" 2>/dev/null && kill -0 "$PID_WEB" 2>/dev/null; do sleep 1; done
gagal "Backend atau frontend berhenti sendiri. Lihat pesan di atas."
