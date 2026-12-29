FROM node:24-bookworm-slim AS ui
WORKDIR /web
COPY web/package*.json ./
RUN npm ci --no-audit --no-fund
COPY web/index.html web/vite.config.js web/tsconfig.json ./
COPY web/public/ ./public/
COPY web/src/ ./src/
COPY docs/pilot-pairs.csv docs/city-results.json /docs/
COPY docs/evidence/compare-*.jpg /docs/evidence/
RUN npm run build

FROM python:3.12-slim
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && pip check && useradd --create-home relay && chown relay /app
COPY main.py engine.py cloud.py contracts.py storage.py ./
COPY docs/PLAYBOOK.md ./docs/PLAYBOOK.md
COPY migrations/ ./migrations/
COPY --from=ui /web/dist ./web/dist
USER relay
CMD ["sh","-c","exec uvicorn main:app --host 0.0.0.0 --port ${PORT:-8000}"]
