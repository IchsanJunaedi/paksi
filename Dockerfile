# Satu image: frontend yang sudah dibangun disajikan oleh backend, jadi cukup satu alamat.
FROM node:24-slim AS web
WORKDIR /web
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

FROM python:3.11-slim
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 FOLDER_WEB=/app/web
WORKDIR /app/backend
COPY backend/requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
COPY backend/app ./app
COPY backend/sql ./sql
COPY --from=web /web/dist /app/web
RUN useradd --create-home paksi && mkdir /app/uploads && chown paksi /app/uploads
USER paksi
VOLUME /app/uploads
EXPOSE 8000
# Migrasi dan akun demo disiapkan setiap mulai; aman dijalankan berulang.
CMD ["sh", "-c", "python -m app.seed && exec uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000} --proxy-headers --forwarded-allow-ips='*'"]
