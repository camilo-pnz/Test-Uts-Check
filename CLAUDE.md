# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Qué es

HU-CHECK UTS: herramienta académica (Trabajo de Grado UTS 2026-2) que evalúa la calidad de historias de usuario (HU) en proyectos de software. Backend FastAPI + motor NLP (spaCy español) y frontend React/Vite. Todo el código, comentarios, mensajes de API y documentación están en **español**; mantén ese idioma. Va por sprints (Hoja de Ruta en `HU-CHECK_UTS_Hoja_de_Ruta.md`); el sprint activo es el 7 (versión 0.7.0).

## Comandos

Backend (desde `backend/`, con `.venv` activado; Python 3.12):
```bash
pip install -r requirements.txt
python -m spacy download es_core_news_md     # obligatorio: sin el modelo, evaluator lanza RuntimeError
python -c "from sentence_transformers import SentenceTransformer; SentenceTransformer('paraphrase-multilingual-MiniLM-L12-v2')"  # similitud (si falta, cae a spaCy)
uvicorn app.main:app --reload                 # :8000, docs en /docs
pytest                                        # toda la suite
pytest tests/test_evaluator.py::test_nombre -v   # un solo test
ruff check . && ruff format --check .         # lo mismo que ejecuta CI
alembic upgrade head
alembic revision --autogenerate -m "desc"
python seed_dev.py                            # siembra 16 usuarios demo (clave: postgres)
python scripts/medir_propuesta_s12.py         # impacto de la propuesta S12 en las 600 HU
```
Frontend (desde `frontend/`):
```bash
npm run dev            # :5173, proxy /api -> VITE_API_URL o localhost:8000
npm run lint           # eslint con --max-warnings 0
npm run test           # vitest run (un archivo: npx vitest run src/test/App.test.tsx)
npm run build          # tsc -b && vite build
npx tsc --noEmit
```
Windows sin Docker: `iniciar.bat` levanta PostgreSQL local, migra, siembra y abre backend y frontend. Con Docker: `docker compose up --build` (front en :80). Dev con hot-reload: `docker compose -f docker-compose.yml -f docker-compose.dev.yml up`.

CI (`.github/workflows/ci.yml`): backend = descarga de modelos (spaCy y Sentence Transformers) + ruff check + ruff format --check + `alembic upgrade head` y `alembic check` sobre SQLite + pytest con SQLite; frontend = lint + vitest + build. Ruff exige anotaciones de tipos (regla `ANN`), línea de 100 y `from __future__ import annotations` es la convención en todos los módulos.

## Arquitectura

**Motor de evaluación (`backend/app/nlp/`)** es el núcleo; lee varios archivos juntos:
- `rubrica/rubrica_v3.yml` (v2.0.0, activa) define dimensiones (estructura, claridad, atomicidad, estimabilidad, criterios_ac), sus pesos, los criterios INVEST de cada una y cada regla (`id`, severidad, `topes`, sugerencia). Las bandas son: aprobada ≥80, revisión 60–79, rechazada <60. `HU_RUBRICA_FILE` selecciona otro archivo: `rubrica_v2.yml` (v1.3.0) y `rubrica_v1.yml` son las anteriores y no se modifican.
- La v3 puntúa por **topes** (`agregacion: topes`), como el Gold Standard: cada regla pone un tope 0–2 a criterios de su dimensión, el nivel del criterio es el tope más bajo y la dimensión es el promedio (`_puntuar_por_topes`). Las rúbricas anteriores siguen con descuentos aditivos. Las señales y reglas propias de la v3 (`_senales_v3`, `_ajustes_v3`, `_hallazgos_v3`) solo se activan con esa agregación; los detectores con frases literales del dataset v1 solo corren con las rúbricas anteriores (`detectores_literales_v1`).
- No edites a mano los topes ni los pesos de la v3 ni de la v4. La v3 se calibró con el 80 % del dataset v2 (resultados en `DataSet/resultados/*_v2.*`). `rubrica_v4.yml` (v2.1.0) es una **candidata no activa**, calibrada con el 80 % de v1 + v2 (480 HU); no superó el criterio de aceptación (ver `informe_recalibracion_v4.txt`). Hoy `python scripts/calibrar_rubrica.py ajustar --aplicar` escribe la v4: parte de los topes de catálogo y solo aplica los cambios estables en ≥3 de 5 pliegues (`validar` muestra la validación cruzada). `comparar` regenera `DataSet/resultados/*_v4.*` (v3 contra v4). La etiqueta C de v1 está en `DataSet/prompts_Dataset_v1/etiquetas_C_v1.json`. Las señales nuevas de la v4 (rol «sistema …», más beneficios vacíos) se activan con `senales_v4: true` para no alterar la v3. Al añadir una regla: señal en `rules.py`/`gherkin.py`, emisión en `_hallazgos_v3`, entrada en el YAML con su tope de catálogo y reajuste. `rubrica/propuesta_s12.yml` (CA016, CA017, C017: Gherkin sin contenido y palabras repetidas) es una propuesta NO activa: sus señales ya están en el código y solo se emiten si la rúbrica activa define las reglas; su activación está pendiente de decisión (medición en `AVANCE_CORRECCIONES.txt`). `tests/test_rubrica_v3.py` fija topes de MAE para que la exactitud no retroceda.
- `rules.py` (`HURuleSet`) detecta patrones con spaCy Matcher/PhraseMatcher y listas léxicas (roles genéricos/técnicos, tecnicismos, términos vagos). `evaluator.py` aplica las reglas por dimensión (`_eval_*`), calcula puntajes y genera `build_explicacion`. `gherkin.py` analiza criterios de aceptación y `templates.py` genera sugerencias. `similarity.py` hace la similitud semántica para duplicados con Sentence Transformers (`paraphrase-multilingual-MiniLM-L12-v2`, solo desde caché local; se precarga en un hilo al arrancar). Si falta el modelo o con `USE_SENTENCE_TRANSFORMERS=0` cae a vectores de spaCy, bastante menos precisos; `/api/health` informa `modelo_similitud`. `clasificar_par` no marca duplicadas dos HU que difieren en una negación.
- spaCy, la rúbrica y el ruleset se cargan como singleton con `lru_cache`; no los recargues por request.
- `app/core/sanitizer.py` se ejecuta antes de evaluar: elimina solo etiquetas HTML reales (no escapa `&`/`<` ni toca «a < b»: React escapa al mostrar) y detecta inyección SQL/prompt y texto sin sentido (gibberish). Middlewares (OWASP): `body_limit.py` (413 sobre `MAX_BODY_BYTES`), `rate_limit.py` y `security_headers.py` (HSTS solo sobre HTTPS). `red.py` (`ip_cliente`, `es_https`) solo acepta `X-Forwarded-For`/`-Proto` de `TRUSTED_PROXIES`. `login_guard.py` frena la fuerza bruta en el login. Rate limit, cupo de IA y login guard viven en memoria por proceso. `config.validar_configuracion` impide arrancar con `ENVIRONMENT=production` y secretos de ejemplo; límites en `config.py`.

**Blindaje de entradas (`backend/app/core/input_guard.py`)**: dependencia global del router v1 que inspecciona el cuerpo JSON de toda petición POST/PUT/PATCH y la corta con 422 (`detail.code == "ENTRADA_NO_PERMITIDA"`) si hay texto aleatorio, texto sin sentido para el dominio o inyección de prompt. La política depende del nombre del campo (ver las constantes `CAMPOS_*`): al añadir un campo de texto nuevo a un schema, decide en cuál va. El control de «sin sentido» usa `app/nlp/corpus/dominio_hu.json`, generado desde el dataset con `python scripts/build_dominio_hu.py` (regenerar si cambia el dataset); `tests/test_input_guard.py` exige que ninguna de las 300 HU quede bloqueada. En el frontend, el interceptor de `api/client.ts` emite un evento que abre `SecurityBlockModal.tsx`.
- Antes de los detectores el texto se normaliza (`normalizar`: NFKC, caracteres invisibles, homoglifos, letras espaciadas) para que no se evada con ofuscación.
- Cada bloqueo se guarda en `security_blocks` (`models/security_block.py`). Quien acumula `GUARD_MAX_BLOCKS` bloqueos en `GUARD_WINDOW_MINUTES` queda en pausa (429, `USUARIO_PAUSADO`); `tests/conftest.py` desactiva la pausa (`GUARD_PAUSE_ENABLED=false`) y el rate limit global (`RATE_LIMIT_ENABLED=false`) porque todas las pruebas comparten IP y base; las pruebas que los necesitan los activan con `monkeypatch`. El blindaje corre antes de validar el esquema, así que tiene su propio tope (`GUARD_MAX_CADENAS`, `GUARD_MAX_CARACTERES`) y ejecuta spaCy en el threadpool. Detecta el JSON con la misma regla que FastAPI (sin cabecera, `application/json` o `+json`): no lo cambies por una comparación del Content-Type.
- Reclamo y revisión: `POST /security/blocks/{id}/appeal` (botón «Creo que es un error» del pop-up; solo el dueño del bloqueo, o la misma IP en 60 min si fue anónimo), `GET /security/blocks` y `PUT /security/blocks/{id}/resolve` para docentes (`SecurityBlocksPanel.tsx` en el panel docente). Un bloqueo marcado `FALSO_POSITIVO` deja de contar para la pausa.
- Llamadas al LLM: todo texto del usuario va envuelto con `dato()` de `llm/prompt_safety.py` y las respuestas se validan con `texto_seguro`/`lista_segura`/`puntaje_seguro` (la IA no puede superar al motor de reglas en más de `MAX_VENTAJA_IA` puntos). Mantén ese patrón al añadir un prompt nuevo.
- Mejoras identificadas y no implementadas: `PENDIENTES_SEGURIDAD.txt`.

**IA generativa (`backend/app/llm/`)** es opcional y desacoplada: `client.py` elige proveedor según `LLM_PROVIDER` (`auto`/`ollama`/`gemini`/`heuristic`) y siempre cae en `heuristics.py`, un fallback offline. Nada del flujo principal debe depender de un LLM externo.

**API**: `app/api/v1/router.py` agrupa los endpoints por sprint (evaluate, auth, projects, stories, semantic, analytics, reviews, exports, assistant, security_audit). `api/deps.py` provee `DbDep`, `get_current_user` (JWT), `UsuarioOpcional` y `require_role`. Roles: `UserRole` (ESTUDIANTE, DOCENTE, ADMIN) en `models/user.py`. El registro público solo crea ESTUDIANTE; DOCENTE exige `DOCENTE_INVITE_CODE` y ADMIN no se registra por la API. Las 16 cuentas demo (`core/demo.py`) entran por `POST /auth/demo-login`, activo solo con `DEMO_MODE` (por defecto, todo salvo `ENVIRONMENT=production`).
- **Permisos por proyecto: siempre con `app/api/permisos.py`** (`proyecto_visible`, `proyecto_para_trabajar`, `proyecto_para_administrar`). Un docente ve los proyectos sin docente pero debe tomarlos (`POST /projects/{id}/claim`) para trabajar en ellos. Sin permiso para ver se responde 404 (no se revelan ids); con permiso para ver pero no para la acción, 403. No reimplementes la regla en un endpoint.
- El estado de una HU solo lo fijan el motor (crear, editar o reevaluar: `_evaluar_y_registrar` en `stories.py`) y la valoración docente; `StoryUpdate` rechaza `status`. Editar el texto o los criterios reevalúa.
- `/assistant/*` (POST) exige sesión y tiene un cupo por usuario (`ASSISTANT_MAX_REQUESTS_PER_MINUTE`). `/evaluate` y `/semantic/similarity` son públicos (Playground); `check-duplicates` exige sesión.

**Base de datos**: `DATABASE_URL` por defecto es SQLite (`hucheck.db`). `db/session.py` cae a SQLite si PostgreSQL no responde, y `init_db()` hace `create_all` más un `ALTER TABLE` defensivo en `projects`. Aun así, los cambios de esquema deben llevar migración Alembic (`alembic/versions/`), compatible con SQLite y PostgreSQL: JSON con `JSON().with_variant(JSONB, "postgresql")` y cambios de columnas con FK dentro de `op.batch_alter_table`. `tests/conftest.py` fuerza `sqlite:///./test_suite.db` para no tocar la base de desarrollo; los tests no deben usar otra.

**Frontend (`frontend/src/`)**: React 18 + Zustand (`store/`, persistencia del token en localStorage bajo `hu-check-auth`) + React Query. `api/client.ts` es el cliente axios con `baseURL /api/v1`, inyecta el JWT y maneja los 401; usa `mensajeDeError(err, porDefecto)` para mostrar errores (nunca `err: any`). `hooks/useModoDemo` y `hooks/useExigirSesion` (antes de llamar a la IA). ESLint 9 con configuración flat (`eslint.config.js`). Alias `@` apunta a `src/`. Vistas principales: `PlaygroundView`, `EvaluationDashboard`, `ProjectsView`, `TeacherDashboard`, `GuideView`.

## Reglas del proyecto

De `.agents/rules/frontend_sprints.md`: ningún sprint está cerrado sólo con backend. Al cerrar un sprint hay que actualizar el frontend en el mismo cambio: pie en `App.tsx`, `/api/health` (sprint y título en `main.py`; la barra superior ya no tiene badge de sprint sino el led de la base de datos, `base_datos` del health), presets de 1 clic en `PlaygroundView.tsx`, y `GuideView.tsx` con pesos y reglas vigentes. Verificar con `npx tsc --noEmit` y `npm run build`.

## Datos y documentos

- Pruebas adversarias: `REPORTE_PRUEBAS_ESTRES_HU-CHECK.txt` (hallazgos S/F/N), `PLAN_CORRECCION_HALLAZGOS.txt` y `AVANCE_CORRECCIONES.txt` (qué se corrigió y cómo se verificó). `backend/tests/test_regresion_ataques.py` fija cada hallazgo corregido.

- `DataSet/`: Gold Standard v1 en `prompts_Dataset_v1/` (300 HU, `dataset_completo_300_hu.json`, `baseline_evaluation_results.json`) y v2 en `dataset_completo_300_hu_v2.json` (otras 300 HU, id 301–600, con criterio C, trampas y evidencias). La rúbrica activa se calibró solo con el 80 % de v2; v1 es control. Resultados de la recalibración en `DataSet/resultados/`. El corpus piloto está en `backend/app/nlp/corpus/hu_piloto.json`.
- `HU-CHECK_UTS_Rubrica_Corpus_Politica_Datos.md`: rúbrica, corpus y política de datos (Ley 1581 de 2012). `PRUEBAS_EVALUACION_HU.md`: plan de pruebas de evaluación.
- `backend/.env` existe localmente y no se versiona; la plantilla es `backend/.env.example`.
- Rama de trabajo actual: `master`; el CI y los PR apuntan a `main`/`develop`.
