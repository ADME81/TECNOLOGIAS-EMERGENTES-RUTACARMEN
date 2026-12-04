# RutaCarmen · imagen única: compila la interfaz y la sirve junto con la API (SS8)
FROM node:20-alpine AS web
WORKDIR /web
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY frontend/ ./
RUN npm run build

FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 MPLBACKEND=Agg
WORKDIR /app
COPY backend/requirements.txt backend/requirements.txt
RUN pip install --no-cache-dir -r backend/requirements.txt
COPY backend/app backend/app
COPY datos/grafo_carmen.json datos/puntos_demanda.csv datos/escenarios_semilla.json datos/poblacion_esquinas.json datos/
COPY docs/presentacion docs/presentacion
COPY --from=web /web/dist frontend/dist
RUN useradd --create-home rutacarmen && mkdir -p /app/var && chown rutacarmen /app/var
USER rutacarmen
ENV DATABASE_URL=sqlite:////app/var/rutacarmen.db
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/api/salud')"
WORKDIR /app/backend
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
