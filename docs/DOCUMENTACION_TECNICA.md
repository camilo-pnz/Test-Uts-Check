# Documentación técnica — HU-CHECK UTS

**Versión:** 0.8.0 (Sprint 8) · **Rúbrica activa:** v3 (2.0.0) · **Fecha:** noviembre de 2026

---

## Contenido

1. [Descripción general](#1-descripción-general)
2. [Arquitectura](#2-arquitectura)
3. [Tecnologías y dependencias](#3-tecnologías-y-dependencias)
4. [Estructura del repositorio](#4-estructura-del-repositorio)
5. [Motor de evaluación NLP](#5-motor-de-evaluación-nlp)
6. [Similitud semántica](#6-similitud-semántica)
7. [IA generativa opcional](#7-ia-generativa-opcional)
8. [API REST](#8-api-rest)
9. [Modelo de datos](#9-modelo-de-datos)
10. [Seguridad](#10-seguridad)
11. [Frontend](#11-frontend)
12. [Instalación y ejecución](#12-instalación-y-ejecución)
13. [Configuración (variables de entorno)](#13-configuración-variables-de-entorno)
14. [Integración continua](#14-integración-continua)
15. [Datos y calibración](#15-datos-y-calibración)
16. [Mantenimiento y extensión](#16-mantenimiento-y-extensión)

---

## 1. Descripción general

HU-CHECK UTS es una aplicación web académica que evalúa automáticamente la calidad de historias de usuario (HU) escritas en español. Combina:

- un **motor de reglas NLP** (spaCy) que califica cinco dimensiones alineadas con INVEST y devuelve un puntaje de 0 a 100, una banda y hallazgos explicados;
- **similitud semántica** (Sentence Transformers) para detectar historias duplicadas o redundantes;
- **gestión de proyectos** con roles (estudiante, docente, administrador), versiones de historias, historial de evaluaciones y valoración docente experta;
- un **asistente de IA generativa opcional** (Ollama o Gemini) con respaldo heurístico sin conexión;
- un **blindaje de entradas** contra inyección de prompt, texto aleatorio y abuso, alineado con OWASP.

Todo el código, los mensajes de la API y la interfaz están en español.

### 1.1 Alcance declarado

Por recomendación del Scrum Master (Sprint 8, `docs/CORRECCIONES_SCRUM_MASTER.md`), el alcance está escrito en la propia aplicación. La fuente única es `frontend/src/alcance.ts`: el Constructor muestra un resumen y la Guía INVEST la versión completa.

- **Dentro del alcance:**
  - construir historias con la plantilla *Como / quiero / para*;
  - escribir criterios Gherkin;
  - evaluar la calidad con INVEST (puntaje, banda y sugerencias);
  - detectar duplicados en el Producto Backlog;
  - que el docente registre requerimientos, valore las historias y vea métricas.
- **Fuera del alcance:**
  - gestionar sprints, tableros o tiempos;
  - estimar puntos de historia;
  - generar código, diseños o pruebas ejecutables;
  - reemplazar la nota del docente;
  - depender de la IA;
  - evaluar idiomas distintos del español.

### 1.2 Terminología de la interfaz

| Pestaña | Identificador interno | Contenido |
|---|---|---|
| **Constructor** (antes «Evaluador») | `playground` | Construcción y evaluación de una historia (`PlaygroundView`) |
| **Producto Backlog** (antes «Proyectos y épicas») | `projects` | Proyectos, requerimientos e historias (`ProjectsView`) |

Los identificadores internos y los endpoints (`/evaluate`, `/projects`) no cambiaron. «Evaluador automático» sigue nombrando al **motor** que califica.

---

## 2. Arquitectura

![Arquitectura](capturas/d01_arquitectura.png)

La aplicación sigue una arquitectura **cliente-servidor en capas**:

| Capa | Componente | Responsabilidad |
|---|---|---|
| Presentación | `frontend/` (React + Vite) | Interfaz, estado de sesión, llamadas a la API |
| Entrada | Middlewares (`app/core/`) | Límite de cuerpo, rate limit, cabeceras de seguridad, CORS |
| Aplicación | `app/api/v1/endpoints/` | Endpoints REST, autenticación JWT, permisos por proyecto |
| Protección | `app/core/input_guard.py` | Inspecciona todo cuerpo JSON de POST, PUT y PATCH antes de validarlo |
| Dominio | `app/nlp/`, `app/llm/`, `app/services/` | Evaluación, similitud, IA, analítica y exportes |
| Persistencia | `app/models/`, `app/db/`, Alembic | ORM SQLAlchemy 2 y migraciones |

**Flujo de evaluación de una HU guardada:**

1. El frontend envía `POST /api/v1/projects/{id}/stories` con el JWT.
2. Los middlewares validan el tamaño del cuerpo y el rate limit.
3. `input_guard` normaliza el texto y lo bloquea con 422 si detecta un ataque. En ese caso registra el bloqueo en `security_blocks`.
4. `permisos.proyecto_para_trabajar` verifica que el usuario pueda trabajar en el proyecto.
5. `sanitizer` elimina las etiquetas HTML.
6. `evaluator` aplica las reglas de la rúbrica v3 y calcula las dimensiones, el puntaje global, la banda y los hallazgos.
7. Se guardan `user_stories`, `acceptance_criteria` y `evaluation_results`. El estado de la HU queda según la banda.

---

## 3. Tecnologías y dependencias

### Backend (Python 3.12)

| Paquete | Versión | Uso |
|---|---|---|
| FastAPI | 0.115.5 | Framework de la API REST y OpenAPI |
| Uvicorn | 0.30.6 | Servidor ASGI |
| SQLAlchemy | 2.0.36 | ORM |
| Alembic | 1.13.3 | Migraciones de esquema |
| psycopg2-binary | 2.9.10 | Driver de PostgreSQL |
| Pydantic / pydantic-settings | 2.9.2 / 2.6.1 | Validación y configuración |
| python-jose | 3.3.0 | Tokens JWT (HS256) |
| passlib[bcrypt] | 1.7.4 | Hash de contraseñas |
| spaCy + `es_core_news_md` | 3.7.6 | Análisis lingüístico en español |
| sentence-transformers | 3.1.1 | Similitud semántica |
| openpyxl | 3.1.5 | Exportación a Excel |
| PyYAML | 6.0.2 | Lectura de la rúbrica |
| pytest / httpx / ruff | 8.3.3 / 0.27.2 / 0.7.4 | Pruebas y calidad de código |

### Frontend (Node.js 20 o superior)

| Paquete | Uso |
|---|---|
| React 18 + TypeScript | Interfaz |
| Vite | Servidor de desarrollo y build |
| Zustand | Estado global; la sesión persiste en `localStorage` con la clave `hu-check-auth` |
| @tanstack/react-query | Caché de datos del servidor |
| Axios | Cliente HTTP con interceptores (JWT, 401, bloqueos) |
| Tailwind CSS | Estilos |
| lucide-react | Íconos |
| Vitest + Testing Library | Pruebas unitarias de componentes |
| Playwright | Pruebas de extremo a extremo y capturas |
| ESLint 9 | Linter (configuración flat, 0 advertencias permitidas) |

### Infraestructura

- **Docker Compose:** servicios `db` (PostgreSQL 16-alpine, :5432), `backend` (:8000) y `frontend` (Nginx, :80).
- **GitHub Actions:** CI de backend y frontend (`.github/workflows/ci.yml`).

---

## 4. Estructura del repositorio

```
HU-CHECK-UTS/
├── backend/
│   ├── app/
│   │   ├── api/
│   │   │   ├── deps.py              # DbDep, get_current_user, UsuarioOpcional, require_role
│   │   │   ├── permisos.py          # proyecto_visible / para_trabajar / para_administrar
│   │   │   └── v1/endpoints/        # auth, projects, requirements, stories, evaluate, semantic,
│   │   │                            # analytics, reviews, exports, assistant, security_audit
│   │   ├── core/                    # config, security (JWT), sanitizer, input_guard,
│   │   │                            # rate_limit, body_limit, login_guard, security_headers, red, demo
│   │   ├── db/                      # base, session (con respaldo a SQLite)
│   │   ├── llm/                     # client, heuristics, prompt_safety
│   │   ├── models/                  # ORM: user, project, story, evaluation, expert_review,
│   │   │                            # security_block, team
│   │   ├── nlp/
│   │   │   ├── evaluator.py         # Motor de evaluación
│   │   │   ├── rules.py             # HURuleSet (Matcher / PhraseMatcher, listas léxicas)
│   │   │   ├── gherkin.py           # Análisis de criterios de aceptación
│   │   │   ├── similarity.py        # Sentence Transformers / spaCy
│   │   │   ├── templates.py         # Sugerencias
│   │   │   ├── rubrica/             # rubrica_v1/v2/v3(activa)/v4(candidata), propuesta_s12
│   │   │   └── corpus/              # hu_piloto.json, dominio_hu.json
│   │   ├── schemas/                 # Modelos Pydantic de entrada y salida
│   │   ├── services/                # analytics, export_service, asignacion
│   │   └── main.py                  # Aplicación FastAPI, middlewares, /api/health
│   ├── alembic/versions/            # 6 migraciones
│   ├── scripts/                     # calibrar_rubrica, build_dominio_hu, medir_propuesta_s12…
│   ├── tests/                       # pruebas pytest (incluye test_sprint8.py)
│   ├── seed_dev.py                  # 16 usuarios demo y proyectos de ejemplo
│   └── requirements.txt / pyproject.toml / Dockerfile
├── frontend/
│   ├── src/
│   │   ├── alcance.ts               # Alcance declarado (Constructor y Guía)
│   │   ├── api/                     # client.ts (axios) e index.ts (servicios)
│   │   ├── components/              # Vistas y modales
│   │   ├── hooks/                   # useModoDemo, useExigirSesion
│   │   ├── store/                   # Zustand
│   │   ├── test/                    # Vitest
│   │   └── types/
│   └── package.json / vite.config.ts / nginx.conf / Dockerfile
├── DataSet/                         # Gold Standard v1 y v2 (600 HU) y resultados
├── docs/                            # Esta documentación, el manual, las pruebas y las capturas
├── docker-compose.yml / docker-compose.dev.yml
└── iniciar.bat                      # Arranque local en Windows sin Docker
```

---

## 5. Motor de evaluación NLP

### 5.1 Componentes

| Archivo | Función |
|---|---|
| `rules.py` (`HURuleSet`) | Detecta patrones con spaCy `Matcher` y `PhraseMatcher` y con listas léxicas: roles genéricos o técnicos, tecnicismos, términos vagos y conectores de historias compuestas. |
| `gherkin.py` | Analiza los criterios de aceptación: estructura *Dado / Cuando / Entonces*, datos concretos, tautologías y verificabilidad. |
| `evaluator.py` | Aplica las reglas por dimensión (`_eval_*`), calcula los puntajes (`_puntuar_por_topes`) y genera la explicación (`build_explicacion`). |
| `templates.py` | Plantillas de sugerencias de mejora. |
| `rubrica/rubrica_v3.yml` | Dimensiones, pesos, criterios INVEST, reglas (`id`, severidad, `topes`, sugerencia) y bandas. |

spaCy, la rúbrica y el conjunto de reglas se cargan **una sola vez** (singleton con `lru_cache`).

### 5.2 Rúbrica v3 (activa)

| Dimensión | Peso | Ejemplos de reglas |
|---|---|---|
| Estructura | 0.13 | E001 falta el rol, E002 falta la acción, E003 falta el beneficio, E004 orden invertido, E010 varios roles |
| Claridad | 0.32 | C001 término vago, C003 doble negación, C007 varios términos vagos, C016 tema sin precisar |
| Atomicidad | 0.14 | A001 historia compuesta o épica, A005 épica en una frase corta, A007 varios roles |
| Estimabilidad | 0.17 | EST003 alcance masivo, EST004 dependencia de otra historia |
| Criterios de aceptación | 0.24 | CA001 sin criterios, CA002 criterio sin Gherkin, CA009 escenario tautológico, CA014 no verificable |

**Agregación por topes:** cada regla que se dispara impone un **tope de 0 a 2** sobre uno o más criterios INVEST de su dimensión. El nivel de cada criterio es el **tope más bajo** que recibe, y la dimensión es el promedio de sus criterios llevado a 0–100. El puntaje global es la suma ponderada de las cinco dimensiones.

**Bandas:** Aprobada ≥ 80 · Requiere revisión de 60 a 79 · Rechazada < 60.

**Otras rúbricas:**

- `HU_RUBRICA_FILE` permite seleccionar otra rúbrica: `rubrica_v2.yml` (1.3.0, descuentos aditivos) o `rubrica_v1.yml`.
- `rubrica_v4.yml` (2.1.0) es una **candidata no activa**: no superó el criterio de aceptación.
- `propuesta_s12.yml` (reglas CA016, CA017 y C017) es una propuesta pendiente de decisión.

### 5.3 Respuesta del evaluador

`POST /api/v1/evaluate` con `{"texto": "...", "criterios": [...]}` devuelve (respuesta real para *«Como estudiante quiero ver mis notas para conocer mi promedio.»*, sin criterios):

```json
{
  "score_global": 71.75,
  "banda": "Requiere revisión",
  "icono_banda": "🔶",
  "scores_dimensiones": { "estructura": 100.0, "claridad": 100.0, "atomicidad": 100.0, "estimabilidad": 75.0, "criterios_ac": 0.0 },
  "hallazgos": [
    { "id_regla": "EST005", "nombre": "Falta de criterios o plantilla sin diligenciar",
      "dimension": "estimabilidad", "severidad": "MAYOR",
      "mensaje": "La ausencia de criterios de aceptación verificables genera incertidumbre para estimar el esfuerzo.",
      "sugerencia": "Completa todos los campos de la historia e incluye escenarios Gherkin concretos…" }
  ],
  "n_hallazgos_por_severidad": { "...": 0 },
  "texto_original": "Como estudiante quiero ver mis notas para conocer mi promedio.",
  "rubrica_version": "2.0.0",
  "catalogo_version": "1.2.0",
  "explicacion": "…", "analisis_criterios": [], "sugerencias_plantilla": [], "metadatos": null
}
```

---

## 6. Similitud semántica

- `similarity.py` usa **Sentence Transformers** con el modelo `paraphrase-multilingual-MiniLM-L12-v2`. El modelo se carga solo desde la caché local y se precarga en un hilo al arrancar.
- Si el modelo no está disponible, o si `USE_SENTENCE_TRANSFORMERS=0`, usa los vectores de spaCy, que son menos precisos. El campo `modelo_similitud` de `/api/health` informa cuál está activo.
- `clasificar_par` clasifica cada par como *independiente*, *afinidad moderada*, *redundancia alta* o *duplicado*. No marca como duplicadas dos HU que solo difieren en una negación.
- Endpoints:
  - `POST /semantic/similarity` (público): compara dos historias.
  - `POST /semantic/check-duplicates`: verifica duplicados de una historia.
  - `GET /semantic/projects/{id}/matrix`: matriz de similitud del proyecto e índice de redundancia.
  - `GET /semantic/stories/{id}/duplicates`: historias parecidas a una historia.

---

## 7. IA generativa opcional

- `llm/client.py` elige el proveedor según `LLM_PROVIDER`: `auto`, `ollama`, `gemini` o `heuristic`. Si el proveedor falla, **siempre** cae a `heuristics.py`, que funciona sin conexión.
- **Ningún flujo principal depende de un LLM externo.**
- Seguridad de los prompts (`llm/prompt_safety.py`):
  - todo texto del usuario va envuelto con `dato()`;
  - las respuestas se validan con `texto_seguro`, `lista_segura` y `puntaje_seguro`;
  - la IA no puede superar al motor de reglas en más de `MAX_VENTAJA_IA` puntos.
- Los endpoints `/assistant/*` (POST) exigen sesión y tienen un cupo por usuario (`ASSISTANT_MAX_REQUESTS_PER_MINUTE`, 10 por defecto).

---

## 8. API REST

Base: `/api/v1`. Documentación interactiva: **Swagger UI** en `/docs` y **ReDoc** en `/redoc`. 🔒 = requiere `Authorization: Bearer <JWT>`.

![Swagger UI](capturas/33_swagger_api.png)

### Evaluación

| Método | Ruta | Descripción | Auth |
|---|---|---|:-:|
| POST | `/evaluate` | Evaluar una historia de usuario | — |
| GET | `/rubrica` | Rúbrica y catálogo de términos vigentes | — |

### Autenticación

| Método | Ruta | Descripción | Auth |
|---|---|---|:-:|
| POST | `/auth/register` | Registrar usuario (ESTUDIANTE; DOCENTE con código de invitación) | — |
| POST | `/auth/login` | Iniciar sesión (formulario OAuth2: `username`, `password`) → JWT | — |
| POST | `/auth/demo-login` | Entrar con una cuenta demo (solo con `DEMO_MODE`) | — |
| GET | `/auth/me` | Usuario autenticado | 🔒 |
| GET | `/auth/users` | Listar usuarios por rol | 🔒 |

### Proyectos e historias

| Método | Ruta | Descripción | Auth |
|---|---|---|:-:|
| GET / POST | `/projects` | Listar o crear proyectos | 🔒 |
| GET / PUT / DELETE | `/projects/{id}` | Detalle, actualización o eliminación | 🔒 |
| POST | `/projects/{id}/claim` | Docente toma un proyecto sin docente | 🔒 |
| PUT | `/projects/{id}/criteria` | Criterios generales del proyecto (docente) | 🔒 |
| GET / POST | `/projects/{id}/stories` | Listar historias o crear una y evaluarla | 🔒 |
| GET / PUT / DELETE | `/stories/{id}` | Detalle, edición (crea una versión y reevalúa) o eliminación | 🔒 |
| GET | `/projects/{id}/requirements` | Listar requerimientos con `stories_count` (quien vea el proyecto) | 🔒 |
| POST | `/projects/{id}/requirements` | Registrar un requerimiento (docente o ADMIN; código automático si se omite) | 🔒 |
| PUT / DELETE | `/requirements/{id}` | Editar o eliminar un requerimiento (docente; al eliminar, sus HU quedan sin requerimiento) | 🔒 |
| PUT | `/stories/{id}/teacher-criteria` | Criterios específicos asignados por el docente | 🔒 |
| POST | `/stories/{id}/evaluate` | Reevaluar | 🔒 |
| GET | `/stories/{id}/history` | Historial de evaluaciones | 🔒 |
| GET | `/stories/{id}/compare` | Comparar las dos últimas evaluaciones | 🔒 |

### Similitud, analítica, valoraciones y exportes

| Método | Ruta | Descripción | Auth |
|---|---|---|:-:|
| POST | `/semantic/similarity` | Similitud entre dos historias | — |
| POST | `/semantic/check-duplicates` | Verificar duplicados | 🔒 |
| GET | `/semantic/projects/{id}/matrix` | Matriz de similitud del proyecto | 🔒 |
| GET | `/semantic/stories/{id}/duplicates` | Historias parecidas | 🔒 |
| GET | `/analytics/projects/{id}` | Métricas del proyecto | 🔒 |
| POST / GET | `/stories/{id}/reviews` | Registrar o listar valoraciones docentes | 🔒 |
| DELETE | `/reviews/{id}` | Eliminar una valoración | 🔒 |
| GET | `/exports/projects/{id}/csv` · `/xlsx` · `/json` | Reportes del proyecto | 🔒 |

### Asistente y seguridad

| Método | Ruta | Descripción | Auth |
|---|---|---|:-:|
| POST | `/assistant/improve-story` | Reescritura INVEST | 🔒 |
| POST | `/assistant/generate-criteria` | Criterios Gherkin | 🔒 |
| POST | `/assistant/explain-rule` | Explicación de una regla | 🔒 |
| POST | `/assistant/evaluate-story` | Calificación con IA | 🔒 |
| POST | `/assistant/assist-construction` | Copiloto de construcción | 🔒 |
| GET | `/assistant/status` | Estado de los proveedores LLM | — |
| GET | `/security/audit` | Auditoría OWASP de la plataforma | — |
| GET | `/security/blocks` | Bloqueos registrados (docentes) | 🔒 |
| POST | `/security/blocks/{id}/appeal` | Reclamar un bloqueo como falso positivo | 🔒 |
| PUT | `/security/blocks/{id}/resolve` | Resolver un bloqueo (docentes) | 🔒 |
| GET | `/api/health`, `/api/v1/ping` | Estado del servicio y de la base de datos (`base_datos`) | — |

### Códigos de respuesta relevantes

| Código | Significado en HU-CHECK |
|---|---|
| 401 | Sin token, token inválido o expirado, o credenciales incorrectas |
| 403 | Sin permiso para la acción (rol insuficiente o proyecto visible pero no editable) |
| 404 | Recurso inexistente **o sin permiso para verlo**: no se revela si el id existe |
| 413 | Cuerpo de la petición mayor que `MAX_BODY_BYTES` |
| 422 | Validación fallida o `ENTRADA_NO_PERMITIDA` (blindaje) |
| 429 | Rate limit, login bloqueado o `USUARIO_PAUSADO` |

---

## 9. Modelo de datos

![Modelo de datos](capturas/d02_modelo_datos.png)

| Tabla | Descripción |
|---|---|
| `users` | Usuarios con rol `ESTUDIANTE`, `DOCENTE` o `ADMIN` y contraseña con hash bcrypt. |
| `projects` | Proyectos con su propietario, docente y estudiante asignados. |
| `user_stories` | Historias con versión y estado (`DRAFT`, `SUBMITTED`, `EVALUATED`, `APPROVED`, `REJECTED`). `requirement_id` (opcional) enlaza la historia con el requerimiento que desglosa. |
| `project_requirements` | Requerimientos del proyecto registrados por el docente (Sprint 8): `code` (único por proyecto: RF-01, RNF-01…), `type` (`FUNCIONAL` / `NO_FUNCIONAL`), `title`, `description`, `priority` (`ALTA` / `MEDIA` / `BAJA`), `order`, `created_by_id`. |
| `acceptance_criteria` | Criterios de cada historia; `by_teacher` marca los que asignó el docente. |
| `project_criteria` | Criterios generales del proyecto definidos por el docente. |
| `evaluation_results` | Una fila por evaluación: puntaje, banda, dimensiones y hallazgos (JSON) y versión de la rúbrica. |
| `expert_reviews` | Valoraciones docentes: puntaje, banda, comentarios y desglose por dimensión. |
| `security_blocks` | Bloqueos del blindaje: tipo, campo, fragmento, IP, estado y reclamo. |
| `teams`, `team_members` | Equipos de trabajo por proyecto. |

**Migraciones Alembic** (`backend/alembic/versions/`):

1. `6840c7dac85f_initial_schema_sprint2`
2. `88963c0263a8_add_expert_reviews_sprint6`
3. `c1d2e3f4a5b6_add_docente_estudiante_to_projects`
4. `d2e3f4a5b6c7_add_criterios_docente`
5. `e3f4a5b6c7d8_add_security_blocks`
6. `f4a5b6c7d8e9_add_project_requirements` (Sprint 8): tabla `project_requirements` y columna `user_stories.requirement_id`

Las migraciones son compatibles con SQLite y PostgreSQL:

- las columnas JSON usan `JSON().with_variant(JSONB, "postgresql")`;
- los cambios de columnas con clave foránea van en `op.batch_alter_table`.

Si PostgreSQL no responde, `db/session.py` cae a SQLite (`hucheck.db`).

---

## 10. Seguridad

### 10.1 Autenticación y autorización

- **JWT HS256** con expiración configurable (30 minutos por defecto). Contraseñas con **bcrypt**.
- **Roles:** `require_role` en `api/deps.py`.
  - El registro público solo crea cuentas ESTUDIANTE.
  - DOCENTE exige `DOCENTE_INVITE_CODE`.
  - ADMIN no se puede registrar por la API.
- **Permisos por proyecto** centralizados en `api/permisos.py`:
  - `proyecto_visible`: sin permiso → 404;
  - `proyecto_para_trabajar` y `proyecto_para_administrar`: visible pero sin permiso → 403.
- El **estado de una HU** solo lo fijan el motor y la valoración docente: `StoryUpdate` rechaza el campo `status` con 422.
- **Requerimientos (Sprint 8):**
  - primero se verifica que el usuario pueda ver el proyecto; si no, responde 404;
  - después, que sea DOCENTE o ADMIN; si no, 403;
  - por último, `proyecto_para_trabajar`.
  - El `requirement_id` de una HU debe pertenecer al mismo proyecto; si no, 422.
  - Los campos `title` y `description` pasan por el blindaje de entradas como texto libre.

### 10.2 Controles OWASP

| Control | Implementación | Riesgo mitigado |
|---|---|---|
| Límite de cuerpo | `body_limit.py` → 413 sobre `MAX_BODY_BYTES` (256 KB) | Denegación de servicio |
| Rate limit | `rate_limit.py`: 120 peticiones por minuto por IP | Abuso y fuerza bruta |
| Protección del login | `login_guard.py`: 5 fallos por cuenta e IP, o 20 por cuenta, en 15 minutos | Fuerza bruta y relleno de credenciales |
| Cabeceras | `security_headers.py`: CSP, X-Frame-Options, X-Content-Type-Options, Referrer-Policy; HSTS solo sobre HTTPS | XSS, clickjacking, sniffing |
| IP real | `red.py`: solo acepta `X-Forwarded-For` y `-Proto` de `TRUSTED_PROXIES` | Suplantación de IP |
| Sanitizador | `sanitizer.py`: elimina etiquetas HTML reales sin alterar «a < b» | XSS almacenado |
| Configuración | `validar_configuracion` impide arrancar en producción con secretos de ejemplo | Mala configuración |

### 10.3 Blindaje de entradas

`core/input_guard.py` es una dependencia global del router v1. Inspecciona **todo cuerpo JSON** de POST, PUT y PATCH **antes** de validar el esquema:

1. **Normaliza** el texto: NFKC, elimina caracteres invisibles, homoglifos y letras espaciadas, para que no se pueda evadir con ofuscación.
2. Aplica una política según el nombre del campo (constantes `CAMPOS_*`) y detecta:
   - **texto aleatorio**;
   - **texto sin sentido para el dominio**, comparándolo con el corpus `nlp/corpus/dominio_hu.json` generado desde el dataset;
   - **inyección de prompt**.
3. Si bloquea, responde 422 con `detail.code = "ENTRADA_NO_PERMITIDA"` y guarda el registro en `security_blocks`.
4. Si un usuario acumula `GUARD_MAX_BLOCKS` (5) bloqueos en `GUARD_WINDOW_MINUTES` (15), queda en pausa: 429 `USUARIO_PAUSADO`.
5. **Reclamos:**
   - el estudiante reclama con `POST /security/blocks/{id}/appeal`;
   - el docente resuelve con `PUT /security/blocks/{id}/resolve`;
   - un bloqueo marcado como `FALSO_POSITIVO` deja de contar para la pausa.

Las mejoras identificadas y aún no implementadas están en `PENDIENTES_SEGURIDAD.txt`. Las pruebas adversarias y sus correcciones están en `REPORTE_PRUEBAS_ESTRES_HU-CHECK.txt`, `PLAN_CORRECCION_HALLAZGOS.txt` y `AVANCE_CORRECCIONES.txt`.

---

## 11. Frontend

| Elemento | Detalle |
|---|---|
| Vistas | `PlaygroundView` (Constructor), `SemanticComparator`, `ProjectsView`, `TeacherDashboard`, `GuideView` |
| Modales | `AuthModal`, `AIAssistantModal`, `TeacherReviewModal`, `SecurityBlockModal`, `AccessibilityShortcutsModal`, `CriteriaEditorModal`, `RequirementModal` (Sprint 8) |
| Estado | `store/index.ts` (Zustand) con `token`, `user`, `activeTab`, `theme`, `fontScale` y `highContrastMode`, persistido en `localStorage` |
| Cliente HTTP | `api/client.ts`: `baseURL /api/v1`, inyecta el JWT, cierra la sesión ante un 401 y emite un evento ante `ENTRADA_NO_PERMITIDA` para abrir `SecurityBlockModal` |
| Errores | `mensajeDeError(err, porDefecto)`; nunca se usa `err: any` |
| Accesibilidad | Atajos Alt + 1…4, H, T, I y K; alto contraste; escala de texto; temas claro y oscuro |
| Alias | `@` → `src/` |

**Indicador de la base de datos:** `GET /api/health` incluye `base_datos` (`activa` o `inactiva`), que se obtiene con una consulta `SELECT 1`. `Navbar.tsx` lo muestra como un punto verde o rojo, sin texto visible (el estado va en el tooltip y en un texto `sr-only`; también rojo si el servidor no responde) y lo consulta cada 15 segundos.

**Regla del proyecto:** al cerrar un sprint se actualizan en el mismo cambio el pie de `App.tsx`, `/api/health` (versión, sprint y título), los presets de `PlaygroundView.tsx` y `GuideView.tsx`.

---

## 12. Instalación y ejecución

### 12.1 Requisitos

- Python 3.12, Node.js 20 o superior y npm.
- PostgreSQL 16 (opcional; sin él se usa SQLite).
- Docker y Docker Compose (opcional).

### 12.2 Backend (local)

```powershell
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python -m spacy download es_core_news_md
python -c "from sentence_transformers import SentenceTransformer; SentenceTransformer('paraphrase-multilingual-MiniLM-L12-v2')"
copy .env.example .env        # y edite los valores
alembic upgrade head
python seed_dev.py            # 16 usuarios demo (solo desarrollo)
uvicorn app.main:app --reload # http://localhost:8000  (docs en /docs)
```

### 12.3 Frontend (local)

```powershell
cd frontend
npm install
npm run dev                   # http://localhost:5173  (proxy /api → localhost:8000)
```

### 12.4 Windows sin Docker

`iniciar.bat` inicia el servicio de PostgreSQL, crea la base `hucheck_db`, aplica las migraciones, siembra los usuarios demo y abre el backend y el frontend en dos ventanas.

### 12.5 Docker

```powershell
docker compose up --build                                                # producción: frontend en :80
docker compose -f docker-compose.yml -f docker-compose.dev.yml up        # desarrollo con recarga
```

### 12.6 Producción: lista de verificación

- `ENVIRONMENT=production`: desactiva `DEMO_MODE` y exige secretos reales.
- `SECRET_KEY` aleatoria de 32 caracteres o más: `python -c "import secrets; print(secrets.token_hex(32))"`.
- Contraseña de PostgreSQL distinta de la de ejemplo.
- `ALLOWED_ORIGINS` con el dominio real y `TRUSTED_PROXIES` con la IP del proxy inverso.
- HTTPS en el proxy (Nginx), para que se active HSTS.
- `DOCENTE_INVITE_CODE` definido si se van a registrar docentes.

---

## 13. Configuración (variables de entorno)

Archivo: `backend/.env` (plantilla `backend/.env.example`). Valores por defecto en `app/core/config.py`.

| Variable | Defecto | Descripción |
|---|---|---|
| `ENVIRONMENT` | `development` | `development`, `staging` o `production` |
| `DATABASE_URL` | `sqlite:///./hucheck.db` | Cadena de conexión (PostgreSQL recomendado) |
| `SECRET_KEY` | valor de ejemplo | Clave de firma JWT (**obligatorio cambiarla**) |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | 30 | Vigencia del token |
| `DOCENTE_INVITE_CODE` | — | Código para registrar docentes |
| `DEMO_MODE` | auto | Cuentas de prueba (`/auth/demo-login`); desactivado en producción. En la interfaz no hay botones: se abren con el comando oculto Ctrl + Alt + - (`SelectorCuentasPrueba.tsx`) |
| `ALLOWED_ORIGINS` | localhost | Orígenes CORS |
| `LLM_PROVIDER` | `auto` | `ollama`, `gemini`, `heuristic` o `auto` |
| `OLLAMA_BASE_URL` / `OLLAMA_MODEL` | `http://localhost:11434` / `llama3:latest` | Proveedor local |
| `GEMINI_API_KEY` / `GEMINI_MODEL` | — / `gemini-flash-lite-latest` | Proveedor en la nube |
| `LLM_TIMEOUT_SECONDS` | 12 | Tiempo máximo por llamada |
| `RATE_LIMIT_ENABLED` / `RATE_LIMIT_MAX_REQUESTS` | `true` / 120 | Límite por IP y minuto |
| `LOGIN_MAX_FALLOS_POR_ORIGEN` / `_POR_CUENTA` / `LOGIN_VENTANA_MINUTOS` | 5 / 20 / 15 | Protección del login |
| `ASSISTANT_MAX_REQUESTS_PER_MINUTE` | 10 | Cupo de IA por usuario |
| `MAX_INPUT_TEXT_LENGTH` | 4000 | Longitud máxima de una HU |
| `MAX_BODY_BYTES` | 262144 | Tamaño máximo del cuerpo |
| `GUARD_PAUSE_ENABLED` / `GUARD_MAX_BLOCKS` / `GUARD_WINDOW_MINUTES` | `true` / 5 / 15 | Pausa por bloqueos |
| `GUARD_MAX_CADENAS` / `GUARD_MAX_CARACTERES` | 300 / 80000 | Topes del blindaje |
| `ENABLE_SECURITY_HEADERS` | `true` | Cabeceras OWASP |
| `TRUSTED_PROXIES` | `[]` | Proxies de los que se aceptan las cabeceras `X-Forwarded-*` |
| `HU_RUBRICA_FILE` | `rubrica_v3.yml` | Rúbrica activa |
| `USE_SENTENCE_TRANSFORMERS` | 1 | 0 para usar spaCy en la similitud |

---

## 14. Integración continua

`.github/workflows/ci.yml` se ejecuta en `push` y `pull_request` hacia `main` y `develop`:

- **Backend:**
  1. descarga de los modelos de spaCy y Sentence Transformers;
  2. `ruff check` y `ruff format --check`;
  3. `alembic upgrade head` y `alembic check` sobre SQLite;
  4. `pytest`.
- **Frontend:** `npm run lint`, `vitest` y `npm run build`.

> La rama de trabajo actual es `master`. Para que el CI se ejecute, publique también la rama `main` o agregue `master` al workflow.

Las convenciones de código las aplica Ruff: anotaciones de tipos (`ANN`), líneas de 100 caracteres y `from __future__ import annotations` en todos los módulos.

---

## 15. Datos y calibración

| Conjunto | Contenido | Uso |
|---|---|---|
| Gold Standard v1 | 300 HU (`DataSet/prompts_Dataset_v1/`) | Control (no se usó para ajustar) |
| Gold Standard v2 | 300 HU (id 301–600) con criterio C, trampas y evidencias | 80 % para calibrar, 20 % para prueba |
| Corpus piloto | `backend/app/nlp/corpus/hu_piloto.json` | Pruebas del motor |

Resultados de la recalibración de la rúbrica v3 (`DataSet/resultados/informe_recalibracion_v2.txt`) sobre el **20 % de prueba de v2** (60 HU que el ajuste nunca vio):

| Métrica | Rúbrica anterior (v2) | Rúbrica v3 (activa) |
|---|---|---|
| MAE | 11.69 | **7.60** |
| RMSE | 15.11 | **9.31** |
| Pearson | 0.759 | **0.916** |
| Spearman | 0.486 | **0.684** |
| Acierto de banda | 73.3 % | **85.0 %** |

En el conjunto de control v1 la v3 obtiene MAE 5.87, Pearson 0.910 y 78.3 % de acierto de banda. El tratamiento de los datos sigue la política de `HU-CHECK_UTS_Rubrica_Corpus_Politica_Datos.md` (Ley 1581 de 2012).

---

## 16. Mantenimiento y extensión

- **Agregar una regla:**
  1. crear la señal en `rules.py` o `gherkin.py`;
  2. emitirla en `_hallazgos_v3`;
  3. agregar la entrada en el YAML con su tope de catálogo;
  4. recalibrar con `python scripts/calibrar_rubrica.py ajustar --aplicar` y validar con `validar`;
  5. `tests/test_rubrica_v3.py` impide que el MAE retroceda.
- **No edite a mano** los topes ni los pesos de la v3 ni de la v4.
- **Nuevo campo de texto en un schema:** decida en qué constante `CAMPOS_*` de `input_guard.py` va.
- **Cambio de esquema:** cree una migración con `alembic revision --autogenerate -m "..."` que sea compatible con SQLite y PostgreSQL.
- **Si cambia el dataset:** regenere el corpus de dominio con `python scripts/build_dominio_hu.py`.
- **Nuevo prompt de IA:** envuelva los datos del usuario con `dato()` y valide la salida con `texto_seguro`, `lista_segura` y `puntaje_seguro`.
- **Nuevo endpoint de proyecto:** use siempre las funciones de `permisos.py`; no reimplemente la regla.
- **Bases creadas antes de una migración:** `init_db()` agrega de forma defensiva las columnas nuevas de `user_stories` (`last_editor_id`, `requirement_id`) y de `acceptance_criteria`. Aun así, aplique `alembic upgrade head` en cada entorno.
