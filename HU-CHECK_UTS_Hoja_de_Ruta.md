# Hoja de ruta — HU-CHECK UTS

Herramienta inteligente para la evaluación de calidad de historias de usuario en proyectos académicos de software.

> Basada en el documento de alcance y requerimientos del proyecto. Donde el documento no especifica una tecnología o estructura, se propone la más pertinente y se marca como **[propuesta añadida]**.

---

## 1. Metodología

**Scrum adaptado a un equipo de 2 personas**, según la sección 20 del documento de alcance:

- Sprints de 1-2 semanas, con revisión semanal y demo funcional al cierre de cada sprint. La integración y validación nunca se dejan para el final.
- Backlog priorizado con dos niveles: **M** (núcleo obligatorio del MVP) y **S** (deseable, aplazable si el tiempo o los recursos lo exigen).
- Revisión cruzada obligatoria: ningún componente crítico se entrega sin que el otro estudiante lo pruebe y documente.
- **[Propuesta añadida]** Tablero Kanban dentro de GitHub Projects para visualizar el backlog Scrum sin depender de una herramienta externa, aprovechando que el documento ya pide "tablero" en la sección de control de versiones.

---

## 2. Stack tecnológico

| Capa | Tecnología definida en el documento | Notas / huecos cubiertos |
|---|---|---|
| Frontend | React + TypeScript + Vite; Tailwind CSS o biblioteca institucional aprobada | **[Propuesta añadida]** React Query para llamadas a la API y Zustand para estado global ligero |
| Backend | Python + FastAPI (API tipada, validación, documentación OpenAPI) | **[Propuesta añadida]** Autenticación con OAuth2 Password Flow + JWT (nativo de FastAPI) para cumplir RF-ACC-001 |
| Persistencia | PostgreSQL + SQLAlchemy + Alembic | JSONB solo para resultados semiestructurados justificados |
| NLP | spaCy (pipeline español, Matcher/PhraseMatcher, componentes propios versionados) | — |
| Semántica | Sentence Transformers (modelo multilingüe preentrenado) | Sin entrenamiento de modelo fundacional |
| IA generativa (opcional) | Ollama local o API autorizada, siempre desacoplada y sustituible | Si no hay recursos, plantillas fijas sustituyen esta capa (contingencia ya prevista en el documento) |
| Contenedores | Docker Compose para app, base de datos y servicios opcionales | **[Propuesta añadida]** un solo `docker-compose.yml` para que la demo sea reproducible en cualquier máquina |
| Pruebas | pytest (backend); Vitest y Playwright (frontend / flujos E2E) | — |
| Calidad | Ruff/Black o equivalentes; ESLint/Prettier; revisión cruzada | — |
| Control de versiones | Git y GitHub, ramas protegidas, issues, tablero, CI básica | **[Propuesta añadida]** GitHub Actions ejecutando pytest + Vitest en cada Pull Request |
| Despliegue piloto | "Un ambiente institucional o de demostración documentado" (no especificado) | **[Propuesta añadida]** Railway o Render como alternativa gratuita para el volumen piloto (60-100 historias), desplegando directo desde Docker Compose, si UTS no ofrece servidor propio |

---

## 3. Roadmap por sprint

| Sprint | Duración | Entregable verificable | Tecnología dominante |
|---|---|---|---|
| **0** | 1 semana | Descubrimiento, referentes, decisiones, repositorio, riesgos, datos de prueba | Git/GitHub; definición de rúbrica inicial |
| **1** | 2 semanas | Rúbrica inicial, reglas, corpus piloto, prototipo de evaluación en consola | spaCy; reglas versionadas; Python puro (sin UI aún) |
| **2** | 2 semanas | Acceso, proyectos, equipos, historias, criterios, versionado | FastAPI + PostgreSQL + Alembic; JWT; React/Vite (CRUD básico) |
| **3** | 2 semanas | Motor de estructura, ambigüedad, claridad, atomicidad y puntuación explicable | spaCy Matcher/PhraseMatcher; catálogo de términos versionado |
| **4** | 2 semanas | Análisis de criterios de aceptación, hallazgos, sugerencias por plantilla, historial | Patrones Gherkin (Dado/Cuando/Entonces); plantillas de texto |
| **5** | 2 semanas | Similitud semántica, calibración de umbral, decisión humana | Sentence Transformers; revisión humana obligatoria |
| **6** | 2 semanas | Panel docente, valoración experta, métricas, reportes, exportaciones | React + gráficas; exportación CSV/XLSX |
| **7** | 2 semanas | IA generativa opcional, seguridad, accesibilidad, rendimiento, operación | Ollama/API opcional; checklist OWASP; pruebas de teclado/foco/contraste |
| **8** | 1 semana | Alineación Scrum (revisión con el Scrum Master): alcance declarado, pestañas «Constructor» y «Producto Backlog», requerimientos del docente desglosados en historias de usuario (ver `docs/CORRECCIONES_SCRUM_MASTER.md`) | FastAPI + Alembic; React; pytest |
| **9** | 1 semana | Validación, correcciones, manuales, demostración, entrega final | pytest/Vitest/Playwright de regresión; documentación final |

**Total: 16 semanas (~4 meses)**, coherente con el periodo académico 2026-2.

---

## 4. Distribución del trabajo

| Responsable | Enfoque |
|---|---|
| Estudiante 1 | Interfaz, experiencia de usuario, flujos de proyectos/historias, paneles, pruebas de interfaz |
| Estudiante 2 | API, modelo de datos, motor de reglas/NLP, evaluación, pruebas de backend |
| Conjunto | Rúbrica, arquitectura, integración, seguridad, corpus, validación, documentación, demostración |
| Revisión cruzada | Ningún componente crítico se entrega sin revisión, prueba y documentación del otro integrante |

Ambos estudiantes deben comprender la solución completa, participar en las decisiones y ser capaces de instalar, demostrar y defender el componente desarrollado por su compañero.

---

## 5. Decisiones pendientes antes de iniciar (sección 27)

Antes del Sprint 0 deben cerrarse con la docente:

- La rúbrica definitiva (dimensiones, pesos, severidades, bandas).
- El corpus autorizado o sintético para validación.
- La disponibilidad de evaluadores expertos.
- La licencia de los modelos preentrenados a usar.
- Si se habilita o no el LLM (local o externo), y con qué recursos.
- La política de datos (finalidad, retención, acceso, anonimización).
- Los usuarios piloto (cursos, docentes, estudiantes, fechas).
- El responsable de la operación posterior al proyecto.

> **Nota de Formalización:** Las especificaciones de la rúbrica v1.2.0, el corpus piloto y la política de tratamiento de datos (Ley 1581 de 2012) se encuentran formalizadas en [HU-CHECK_UTS_Rubrica_Corpus_Politica_Datos.md](./HU-CHECK_UTS_Rubrica_Corpus_Politica_Datos.md).

---

*Documento generado a partir de "HU-CHECK UTS — Alcance y Requerimientos" (versión de formulación, agosto de 2026).*
