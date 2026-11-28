# HU-CHECK UTS — imagen única (frontend + backend) para desplegar en un solo contenedor
# (Azure App Service, Hugging Face Spaces u otro).
#
# Modos de compilación:
#  - Con el código de la carpeta actual (GitHub Actions, local):
#      docker build --build-arg REPO_URL= -t hu-check-uts .
#  - Clonando el repositorio público (cuando solo se sube este Dockerfile, p. ej. a un Space).
#
# Variables que se configuran en la plataforma (nunca en este archivo):
#   DATABASE_URL (PostgreSQL de Neon), SECRET_KEY, DOCENTE_INVITE_CODE

# ─── 1. Código fuente ─────────────────────────────────────────────────────────
FROM alpine/git:2.45.2 AS fuente
ARG REPO_URL=https://github.com/camilo-pnz/Test-Uts-Check.git
ARG REPO_REF=main
COPY . /src
RUN if [ -n "$REPO_URL" ]; then \
        rm -rf /src && git clone --depth 1 --branch "$REPO_REF" "$REPO_URL" /src; \
    fi \
    && test -f /src/backend/requirements.txt

# ─── 2. Frontend (build estático de Vite) ─────────────────────────────────────
FROM node:20-alpine AS frontend
WORKDIR /src/frontend
COPY --from=fuente /src/frontend/package*.json ./
RUN npm ci
COPY --from=fuente /src/frontend ./
RUN npm run build

# ─── 3. Backend (FastAPI) sirviendo también la interfaz ───────────────────────
FROM python:3.12-slim

# Hugging Face ejecuta el contenedor con el usuario 1000
RUN useradd -m -u 1000 user
USER user
ENV HOME=/home/user \
    PATH=/home/user/.local/bin:$PATH \
    HF_HOME=/home/user/.cache/huggingface \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1
WORKDIR /home/user/app

# PyTorch solo CPU (evita descargar ~2 GB de CUDA) y luego el resto de dependencias
COPY --from=fuente --chown=user /src/backend/requirements.txt .
RUN pip install --user torch --index-url https://download.pytorch.org/whl/cpu \
    && pip install --user -r requirements.txt

# Modelos dentro de la imagen: el backend los carga sin red
RUN python -m spacy download es_core_news_md \
    && python -c "from sentence_transformers import SentenceTransformer; SentenceTransformer('paraphrase-multilingual-MiniLM-L12-v2')"

COPY --from=fuente --chown=user /src/backend ./
COPY --from=frontend --chown=user /src/frontend/dist ./frontend_dist

# Configuración del despliegue (los secretos van en el Space, no aquí)
ENV ENVIRONMENT=production \
    FRONTEND_DIR=/home/user/app/frontend_dist \
    FRAME_ANCESTORS="'none'" \
    TRUSTED_PROXIES='["10.0.0.0/8","172.16.0.0/12","192.168.0.0/16","100.64.0.0/10","169.254.0.0/16","127.0.0.1/32"]' \
    RATE_LIMIT_MAX_REQUESTS=600 \
    LLM_PROVIDER=heuristic

EXPOSE 7860
# En Azure App Service, definir WEBSITES_PORT=7860 en la configuración
# Migraciones contra Neon y arranque. Un solo proceso: el rate limit y el bloqueo de login
# viven en memoria y deben ser compartidos por todas las peticiones.
CMD ["sh", "-c", "alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port 7860"]
