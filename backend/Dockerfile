# ─── Etapa base ───────────────────────────────────────────────────────────────
FROM python:3.12-slim AS base

WORKDIR /app

# Variables de entorno para Python
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

# Dependencias del sistema (psycopg2 necesita libpq)
RUN apt-get update && apt-get install -y --no-install-recommends \
    libpq-dev \
    gcc \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --upgrade pip && pip install -r requirements.txt

# Modelos de NLP dentro de la imagen: spaCy (motor de reglas) y Sentence Transformers
# (similitud). El backend los carga sin red (local_files_only).
RUN python -m spacy download es_core_news_md \
    && python -c "from sentence_transformers import SentenceTransformer; SentenceTransformer('paraphrase-multilingual-MiniLM-L12-v2')"

# ─── Etapa de desarrollo (hot-reload) ─────────────────────────────────────────
FROM base AS development
# El código se monta como volumen; uvicorn --reload detecta cambios
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--reload"]

# ─── Etapa de producción ──────────────────────────────────────────────────────
FROM base AS production
COPY ./app ./app
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "2"]
