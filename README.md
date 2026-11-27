# HU-CHECK UTS

> **Herramienta inteligente para la evaluación de calidad de historias de usuario en proyectos académicos de software.**  
> Universidad de Trabajo Social (UTS) — Trabajo de Grado 2026-2.

---

## Stack tecnológico

| Capa | Tecnología |
|---|---|
| Frontend | React 18 + TypeScript + Vite + Tailwind CSS v3 |
| Estado / Data | Zustand + React Query |
| Backend | Python 3.12 + FastAPI + Alembic |
| Base de datos | PostgreSQL 16 |
| NLP | spaCy (pipeline español) |
| Semántica | Sentence Transformers (multilingüe) |
| Contenedores | Docker Compose |
| Pruebas | pytest · Vitest · Playwright |
| CI | GitHub Actions |

---

## Requisitos previos

- Docker Desktop ≥ 4.x
- Node.js ≥ 20 (desarrollo local sin Docker)
- Python ≥ 3.12 (desarrollo local sin Docker)
- Git

---

## Inicio rápido (Docker — recomendado)

```bash
# 1. Clonar
git clone https://github.com/<org>/HU-CHECK-UTS.git
cd HU-CHECK-UTS

# 2. Configurar variables de entorno
cp backend/.env.example backend/.env
# Editar backend/.env con tus valores

# 3. Levantar todos los servicios
docker compose up --build

# Accesos:
#   Frontend  →  http://localhost
#   Backend   →  http://localhost:8000
#   API Docs  →  http://localhost:8000/docs
```

---

## Desarrollo local (sin Docker)

### Backend

```bash
cd backend
python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS / Linux
source .venv/bin/activate

pip install -r requirements.txt

# Copiar y editar variables de entorno
cp .env.example .env

# Aplicar migraciones (requiere PostgreSQL corriendo)
alembic upgrade head

# Iniciar servidor con hot-reload
uvicorn app.main:app --reload
```

### Frontend

```bash
cd frontend
npm install
npm run dev
# Disponible en http://localhost:5173
```

---

## Comandos útiles

| Acción | Comando |
|---|---|
| Levantar en modo desarrollo (hot-reload) | `docker compose -f docker-compose.yml -f docker-compose.dev.yml up` |
| Ejecutar tests backend | `cd backend && pytest` |
| Ejecutar tests frontend | `cd frontend && npm run test` |
| Tests E2E | `cd frontend && npm run test:e2e` |
| Lint backend | `cd backend && ruff check .` |
| Lint frontend | `cd frontend && npm run lint` |
| Nueva migración | `cd backend && alembic revision --autogenerate -m "descripcion"` |
| Aplicar migraciones | `cd backend && alembic upgrade head` |

---

## Estructura del proyecto

```
HU-CHECK-UTS/
├── .github/workflows/    # CI con GitHub Actions
├── backend/              # API FastAPI + motor NLP
│   ├── app/
│   │   ├── api/v1/       # Rutas REST
│   │   ├── core/         # Config, seguridad, JWT
│   │   ├── db/           # Engine, sesión SQLAlchemy
│   │   ├── models/       # Modelos ORM
│   │   ├── schemas/      # Schemas Pydantic
│   │   └── nlp/          # Módulo de evaluación (Sprint 1+)
│   ├── alembic/          # Migraciones de BD
│   └── tests/            # pytest
└── frontend/             # App React + TypeScript
    └── src/
        ├── api/          # React Query hooks
        ├── components/   # Componentes reutilizables
        ├── pages/        # Vistas / rutas
        └── store/        # Estado global Zustand
```

---


---

## Documentación de la API

Una vez levantado el backend, la documentación interactiva está disponible en:

- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

---

## Documentación del Proyecto y Hoja de Ruta

- [HU-CHECK_UTS_Hoja_de_Ruta.md](./HU-CHECK_UTS_Hoja_de_Ruta.md): Roadmap completo y alcance técnico por cada uno de los 8 Sprints.
- [HU-CHECK_UTS_Rubrica_Corpus_Politica_Datos.md](./HU-CHECK_UTS_Rubrica_Corpus_Politica_Datos.md): Informe técnico de la Rúbrica v1.2.0 (pesos y reglas INVEST), Corpus de validación piloto y Política de Tratamiento de Datos (Ley 1581 de 2012).

---

## Equipo

| Rol | Enfoque |
|---|---|
| Estudiante 1 | Frontend, UX, paneles, pruebas de interfaz |
| Estudiante 2 | API, modelo de datos, motor NLP, pruebas de backend |

---

*HU-CHECK UTS © 2026 — Universitaria Tecnologica de Santander. Proyecto académico.*
