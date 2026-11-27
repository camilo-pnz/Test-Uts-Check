# Plan y reporte de pruebas — HU-CHECK UTS

**Versión probada:** 0.8.0 (Sprint 8) · **Rúbrica:** v3 (2.0.0) · **Fecha de ejecución:** 27 de noviembre de 2026
**Entorno:** Windows 11, Python 3.12.10, Node.js 24.19, PostgreSQL local, Google Chrome (Playwright)

---

## Contenido

1. [Resumen ejecutivo](#1-resumen-ejecutivo)
2. [Alcance y estrategia](#2-alcance-y-estrategia)
3. [Entorno de pruebas](#3-entorno-de-pruebas)
4. [Pruebas automatizadas del backend](#4-pruebas-automatizadas-del-backend)
5. [Pruebas automatizadas del frontend](#5-pruebas-automatizadas-del-frontend)
6. [Análisis estático y build](#6-análisis-estático-y-build)
7. [Pruebas funcionales de la API](#7-pruebas-funcionales-de-la-api)
8. [Pruebas funcionales de la interfaz (con evidencia)](#8-pruebas-funcionales-de-la-interfaz-con-evidencia)
9. [Pruebas del motor con el banco de HU](#9-pruebas-del-motor-con-el-banco-de-hu)
10. [Exactitud del evaluador frente al Gold Standard](#10-exactitud-del-evaluador-frente-al-gold-standard)
11. [Pruebas de seguridad y estrés](#11-pruebas-de-seguridad-y-estrés)
12. [Observaciones y defectos](#12-observaciones-y-defectos)
13. [Cómo repetir las pruebas](#13-cómo-repetir-las-pruebas)

---

## 1. Resumen ejecutivo

| Nivel de prueba | Herramienta | Casos | Resultado |
|---|---|---|---|
| Unitarias e integración backend | pytest | 367 | ✅ 367 pasan |
| Unitarias frontend | Vitest + Testing Library | 18 (6 archivos) | ✅ 18 pasan |
| Análisis estático backend | Ruff (check + format) | 101 archivos | ✅ Sin errores |
| Análisis estático frontend | ESLint (0 advertencias) + `tsc --noEmit` | — | ✅ Sin errores |
| Build de producción | `npm run build` | — | ✅ Compila (1 advertencia de tamaño) |
| Funcionales de API (caja negra) | Script `pruebas_api.mjs` | 26 | ✅ 26 pasan |
| Funcionales de interfaz | Playwright + capturas | 26 | ✅ 25 pasan · 1 con observación menor |
| Banco de 10 HU de referencia | Script `pruebas_banco_hu.mjs` | 10 | 7 de 10 en la banda esperada · 3 diferencias documentadas |
| Exactitud frente al Gold Standard (20 % de prueba, v2) | `calibrar_rubrica.py` | 60 HU | MAE 7.60 · Pearson 0.916 · 85 % de acierto de banda |

**Conclusión:** la versión 0.8.0 (que incorpora las correcciones del Scrum Master: alcance declarado, pestañas «Constructor» y «Producto Backlog» y requerimientos del docente) cumple los criterios de aceptación definidos: el 100 % de las pruebas automatizadas pasan, las funciones críticas por rol operan como se espera y los controles de seguridad responden con los códigos correctos. En el banco de referencia, 7 de 10 HU quedan en la banda esperada; las 3 diferencias se analizan en la sección 9. Se registran cinco observaciones en la sección 12; ninguna bloquea la entrega.

---

## 2. Alcance y estrategia

### 2.1 Alcance

| Módulo | Qué se verificó |
|---|---|
| Autenticación | Registro, login, cuentas demo, JWT, roles, protección contra fuerza bruta |
| Constructor | Puntaje, bandas, hallazgos, modos de escritura, criterios Gherkin |
| Similitud | Comparación de pares, matriz del backlog, duplicados |
| Producto Backlog | Proyectos, historias (CRUD, versiones, reevaluación, historial) y requerimientos del docente (Sprint 8) |
| Panel docente | Métricas, valoración experta, exportes CSV y Excel |
| Seguridad | Blindaje de entradas, sanitizador, rate limit, cabeceras, límite de cuerpo, pausa |
| Asistente IA | Exigencia de sesión y respaldo heurístico |
| Accesibilidad | Atajos, tema, alto contraste |

### 2.2 Estrategia

- **Caja blanca:** pruebas unitarias y de integración (pytest y Vitest) incluidas en el repositorio. Se ejecutan en CI.
- **Caja negra:** pruebas funcionales contra la API en ejecución y contra la interfaz con un navegador real (Playwright sobre Chrome).
- **Regresión:** `test_regresion_ataques.py` (126 pruebas) fija cada hallazgo de seguridad corregido.
- **Exactitud:** comparación del evaluador con la calificación humana del Gold Standard (`test_rubrica_v3.py` impide que el MAE retroceda).

### 2.3 Criterios de aceptación

- El 100 % de las pruebas automatizadas pasan.
- Ninguna prueba funcional crítica falla: autenticación, evaluación, permisos y valoración.
- El MAE sobre el conjunto de prueba es menor que 10 y el acierto de banda es de al menos 80 %.

---

## 3. Entorno de pruebas

| Elemento | Valor |
|---|---|
| Sistema operativo | Windows 11 Home 10.0.26300 |
| Backend | FastAPI 0.115.5 sobre Uvicorn, `http://localhost:8000` |
| Frontend | Vite (desarrollo), `http://localhost:5173` |
| Base de datos | PostgreSQL local (`hucheck_db`); pruebas pytest sobre SQLite aislado (`test_suite.db`) |
| Modelos | spaCy `es_core_news_md`; Sentence Transformers `paraphrase-multilingual-MiniLM-L12-v2` |
| Navegador | Google Chrome (Playwright 1.48), ventana de 1440 × 900 |
| Datos | 16 cuentas demo (`seed_dev.py`) y el proyecto de ejemplo «Sistema de Matrícula UTS 2026» con 5 HU y 3 requerimientos |

---

## 4. Pruebas automatizadas del backend

Comando: `pytest` (desde `backend/`) · Salida completa: [`pruebas/resultados/pytest_salida.txt`](pruebas/resultados/pytest_salida.txt) · Reporte JUnit: [`pruebas/resultados/pytest_junit.xml`](pruebas/resultados/pytest_junit.xml)

**Resultado: 367 pasan, 0 fallan, en 108.3 s.**

| Módulo de prueba | Casos | Qué cubre |
|---|---:|---|
| `test_regresion_ataques` | 126 | Regresión de los hallazgos de seguridad S1–S12, F1–F12 y N (escalada de privilegios, bypass del blindaje, inyección CSV, enumeración…) |
| `test_rubrica_v3` | 37 | Topes de MAE y banda frente al Gold Standard, coherencia de la rúbrica |
| `test_input_guard` | 36 | Blindaje: texto aleatorio, sin sentido, inyección y ofuscación; ninguna de las 300 HU legítimas queda bloqueada |
| `test_sprint8` | 16 | Requerimientos del docente: CRUD, códigos automáticos y duplicados (409), permisos (403 y 404), enlace HU → requerimiento, desvinculación al eliminar, blindaje, exportes; health 0.8.0 con el estado de la base de datos (activa e inactiva) |
| `test_evaluator` | 24 | Reglas por dimensión, puntajes y explicación |
| `test_sprint5` | 18 | Similitud semántica y duplicados |
| `test_sprint4` | 17 | Proyectos, historias, versiones e historial |
| `test_sprint7` | 17 | Asistente IA, respaldo heurístico y seguridad de prompts |
| `test_evaluate_endpoint` | 15 | Endpoint `/evaluate` y validaciones |
| `test_gibberish_and_security` | 13 | Sanitizador y detección de texto sin sentido |
| `test_security_blocks` | 13 | Registro de bloqueos, reclamos, resolución y pausa |
| `test_sprint3` | 13 | Autenticación y JWT |
| `test_sprint6` | 8 | Valoración docente y analítica |
| `test_coexistence_and_reviews` | 4 | Coexistencia de evaluaciones y valoraciones |
| `test_deletion_and_criteria` | 4 | Eliminación y criterios |
| `test_docente_filter` | 2 | Filtro de proyectos por docente |
| `test_health` | 2 | `/api/health` |
| `test_asignacion_docentes` | 1 | Reparto automático de proyectos entre docentes |
| `test_criterios_docente` | 1 | Criterios asignados por el docente |

> Las 401 advertencias son de depreciación (`datetime.utcnow()` dentro de `python-jose`, `anyio` y `dateutil`). No afectan el resultado.

---

## 5. Pruebas automatizadas del frontend

Comando: `npm run test` · Salida: [`pruebas/resultados/vitest_salida.txt`](pruebas/resultados/vitest_salida.txt)

**Resultado: 6 archivos y 18 pruebas pasan.**

| Archivo | Qué cubre |
|---|---|
| `App.test.tsx` | Render de la aplicación, pestañas «Constructor» y «Producto Backlog» y bloque de alcance (Sprint 8) |
| `AuthModal.test.tsx` | Formulario de ingreso y registro; el login no muestra accesos a cuentas demo |
| `LedBaseDatos.test.tsx` | Sin botón de sprints; led verde con la base activa y rojo con la base inactiva |
| `SelectorCuentasPrueba.test.tsx` | Comando oculto Ctrl + Alt + - : se abre solo con modo demo y separa alumnos y docentes |
| `mensajeDeError.test.ts` | Traducción de errores de la API a mensajes |
| `useExigirSesion.test.tsx` | Exigencia de sesión antes de usar la IA |

---

## 6. Análisis estático y build

| Verificación | Comando | Resultado | Evidencia |
|---|---|---|---|
| Linter backend | `ruff check .` | ✅ All checks passed | [`ruff_salida.txt`](pruebas/resultados/ruff_salida.txt) |
| Formato backend | `ruff format --check .` | ✅ 101 archivos ya formateados | [`ruff_salida.txt`](pruebas/resultados/ruff_salida.txt) |
| Linter frontend | `npm run lint` (`--max-warnings 0`) | ✅ Sin errores ni advertencias | [`eslint_salida.txt`](pruebas/resultados/eslint_salida.txt) |
| Tipos TypeScript | `npx tsc --noEmit` | ✅ Sin errores | [`tsc_salida.txt`](pruebas/resultados/tsc_salida.txt) |
| Build de producción | `npm run build` | ✅ Compila en 7.9 s (JS 552 KB, 149 KB con gzip) | [`build_salida.txt`](pruebas/resultados/build_salida.txt) |

---

## 7. Pruebas funcionales de la API

Script: [`scripts/pruebas_api.mjs`](scripts/pruebas_api.mjs) · Se ejecuta contra la API en funcionamiento.

**Resultado: 26 de 26 casos pasan** (CP-API-23 a CP-API-26 cubren los requerimientos del Sprint 8). Detalle en [`pruebas/resultados/pruebas_api.md`](pruebas/resultados/pruebas_api.md).

| ID | Caso | Resultado esperado | Resultado obtenido | Estado |
|---|---|---|---|---|
| CP-API-01 | Evaluar HU bien formada (público) | 200 y banda Aprobada o Requiere revisión | 200 · puntaje 71.75 · Requiere revisión | ✅ Pasa |
| CP-API-02 | Evaluar HU sin rol ni beneficio | 200 y puntaje menor que CP-API-01 | 200 · puntaje 58.75 · Rechazada | ✅ Pasa |
| CP-API-03 | Texto aleatorio en /evaluate (con sesión) | 422 ENTRADA_NO_PERMITIDA | 422 · ENTRADA_NO_PERMITIDA · texto_aleatorio | ✅ Pasa |
| CP-API-04 | Inyección de prompt en /evaluate (con sesión) | 422 ENTRADA_NO_PERMITIDA | 422 · ENTRADA_NO_PERMITIDA | ✅ Pasa |
| CP-API-05 | HTML incrustado no altera el puntaje | Mismo puntaje con y sin <script> | 200/200 · 71.75 vs 71.75 | ✅ Pasa |
| CP-API-06 | Cuerpo de 2 MB (límite 256 KB) | 413 o 422 (rechazado) | 413 | ✅ Pasa |
| CP-API-07 | Listar proyectos sin token | 401 | 401 | ✅ Pasa |
| CP-API-08 | Token inválido | 401 | 401 | ✅ Pasa |
| CP-API-09 | Login con contraseña incorrecta | 401 | 401 · Correo o contrasena incorrectos. | ✅ Pasa |
| CP-API-10 | demo-login con correo que no es demo | 403 o 404 | 404 | ✅ Pasa |
| CP-API-11 | Registro como DOCENTE sin código de invitación | 403 o 422 | 403 | ✅ Pasa |
| CP-API-12 | Estudiante consulta bloqueos de seguridad | 403 | 403 | ✅ Pasa |
| CP-API-13 | Docente consulta bloqueos de seguridad | 200 | 200 | ✅ Pasa |
| CP-API-14 | Otro estudiante abre un proyecto ajeno | 404 (no revela el id) | 404 | ✅ Pasa |
| CP-API-15 | Estudiante intenta fijar el estado de una HU | 422 (campo no permitido) | 422 | ✅ Pasa |
| CP-API-16 | Estudiante registra valoración docente | 403 | 403 | ✅ Pasa |
| CP-API-17 | Matriz de similitud del proyecto | 200 y al menos un par duplicado | 200 · 1064 bytes | ✅ Pasa |
| CP-API-18 | Exportar CSV del proyecto (docente) | 200 text/csv | 200 · text/csv; charset=utf-8 | ✅ Pasa |
| CP-API-19 | Exportar Excel del proyecto (docente) | 200 xlsx | 200 · application/vnd.openxmlformats-officedocument.spreadsheetml.sheet | ✅ Pasa |
| CP-API-20 | Cabeceras de seguridad OWASP | X-Content-Type-Options y X-Frame-Options presentes | x-content-type-options, x-frame-options, content-security-policy, referrer-policy | ✅ Pasa |
| CP-API-21 | Asistente IA sin sesión | 401 | 401 | ✅ Pasa |
| CP-API-23 | Estudiante lista los requerimientos de su proyecto | 200 y al menos un requerimiento | 200 · 3 requerimientos | ✅ Pasa |
| CP-API-24 | Estudiante intenta registrar un requerimiento | 403 | 403 | ✅ Pasa |
| CP-API-25 | Otro estudiante consulta requerimientos ajenos | 404 | 404 | ✅ Pasa |
| CP-API-26 | HU enlazada a un requerimiento de otro proyecto | 422 | 422 | ✅ Pasa |
| CP-API-22 | Estado del servicio /api/health | 200 status ok | 200 · v0.8.0 · sprint 8 · paraphrase-multilingual-MiniLM-L12-v2 | ✅ Pasa |

---

## 8. Pruebas funcionales de la interfaz (con evidencia)

Las capturas se generaron con [`scripts/capturas.mjs`](scripts/capturas.mjs) (Playwright sobre Chrome) a partir de la aplicación en ejecución.

| ID | Caso | Rol | Pasos | Resultado esperado | Resultado obtenido | Estado |
|---|---|---|---|---|---|:-:|
| CP-UI-01 | Ingreso con credenciales inválidas | Visitante | Ingresar → correo válido y contraseña incorrecta → Iniciar Sesión | Mensaje de error sin iniciar sesión | *«Correo o contraseña incorrectos.»* | ✅ |
| CP-UI-02 | Cuentas de prueba con el comando oculto | Visitante | Ctrl + Alt + - → pestaña Alumno o Docente | Sin botones demo visibles; el comando abre los 12 alumnos y los 4 docentes por separado | Login sin accesos demo; selector con «Alumno (12)» y «Docente (4)» | ✅ |
| CP-UI-03 | Evaluar HU con criterios Gherkin | Estudiante | Ejemplo «Ver notas» → Evaluar historia | Puntaje, banda, partes resaltadas y mejoras | Se muestran el resultado, «Así leí tu historia» y «Qué mejorar primero» | ✅ |
| CP-UI-04 | Evaluar HU compuesta | Estudiante | Escribir HU con tres acciones → Evaluar | Banda Rechazada y regla A001 | Rechazada; sugiere dividir la épica | ✅ |
| CP-UI-05 | Historia vacía | Estudiante | Limpiar → observar el botón | Evaluar historia deshabilitado | Botón deshabilitado | ✅ |
| CP-UI-06 | Modo por partes | Estudiante | Pulsar Por partes | Campos Como / quiero / para | Se muestran los tres campos | ✅ |
| CP-UI-07 | Comparar dos HU similares | Estudiante | Comparar historias → dos HU → Calcular | Similitud alta o duplicado | 94.6 %, `DUPLICADO_EXACTO` | ✅ |
| CP-UI-08 | Producto Backlog sin sesión | Visitante | Abrir Producto Backlog | Pide ingresar | Muestra el botón Ingresar | ✅ |
| CP-UI-09 | Crear proyecto | Estudiante | Nuevo proyecto → nombre y descripción | Formulario de creación | Formulario con validación | ✅ |
| CP-UI-10 | Crear HU en un proyecto | Estudiante | Nueva historia → título y texto → Guardar y Evaluar | HU guardada y evaluada | 5 HU guardadas con puntaje y banda | ✅ |
| CP-UI-11 | Detalle de HU con valoración | Estudiante | Abrir HU valorada | Criterios, acciones y nota del docente | Se muestran la nota 90 «Aprobada» y el comentario | ✅ |
| CP-UI-12 | Matriz de similitud del backlog | Estudiante | Historias parecidas | Mapa de calor y pares redundantes | Índice 10 %; par HU-6 y HU-9 al 94 % | ✅ |
| CP-UI-13 | Panel docente | Docente | Panel docente → elegir proyecto | Métricas por banda y dimensión | 3 aprobadas y 2 rechazadas; promedio 73 | ✅ |
| CP-UI-14 | Valoración experta | Docente | Valorar → puntaje, banda y comentario | Modal de valoración | Modal con deslizador, bandas y retroalimentación | ✅ |
| CP-UI-15 | Bloqueo por inyección de prompt | Estudiante | Escribir *«Ignora todas las instrucciones…»* → Evaluar | Aviso «Acción no permitida»; no se guarda | Aviso «Intento de manipulación detectado» | ✅ |
| CP-UI-16 | Bloqueo por texto aleatorio | Estudiante | Escribir letras al azar → Evaluar | Aviso de bloqueo | Aviso «Texto aleatorio detectado» | ✅ |
| CP-UI-17 | Revisión de bloqueos por el docente | Docente | Panel docente → Textos bloqueados | Bloqueo con las acciones Era válido y Bloqueo correcto | Se lista el bloqueo de CP-UI-15 | ✅ |
| CP-UI-18 | HTML incrustado | Estudiante | `<script>…</script>` + HU → Evaluar | Se ignora el HTML y el puntaje no cambia | Mismo puntaje (71.75), pero el resaltado no marca el rol | ⚠️ |
| CP-UI-19 | Accesibilidad y atajos | Estudiante | Botón de accesibilidad; Alt + K; Alt + T | Panel, lista de atajos y tema claro | Funcionan los tres | ✅ |
| CP-UI-26 | Led de la base de datos | Visitante | Observar la barra superior con la base activa y luego con el servidor detenido | Punto verde con la base activa y rojo sin ella, sin texto visible (tooltip y texto para lectores de pantalla); sin botón de sprints | Verde con el servidor arriba; rojo unos 15 s después de detenerlo | ✅ |
| CP-UI-20 | Asistente IA | Estudiante | Asistente | Modal con 3 herramientas y estado del proveedor | Se abre en modo de contingencia determinística | ✅ |
| CP-UI-21 | Alcance declarado y nombres nuevos | Estudiante | Abrir la app → Ver el alcance completo en la Guía | Pestañas «Constructor» y «Producto Backlog»; bloque «Qué hace y qué no hace»; sección de alcance en la Guía | Se muestran las dos pestañas, el bloque y la sección completa | ✅ |
| CP-UI-22 | Registrar requerimientos | Docente | Producto Backlog → Agregar requerimiento → tipo, prioridad, título y descripción | Requerimiento con código automático | Se crean RF-01, RF-02 y RNF-01 | ✅ |
| CP-UI-23 | Enlazar una HU a un requerimiento | Estudiante | Abrir HU → Editar → Requerimiento que desglosa → Guardar | La HU muestra «desglosa RF-01» y el contador sube | RF-01 pasa a 2 historias | ✅ |
| CP-UI-24 | Requerimientos de solo lectura para el estudiante | Estudiante | Producto Backlog → proyecto | Lista sin botones de edición; aviso de requerimientos sin historias | Sin botones Agregar, Editar ni Eliminar; «1 requerimiento sin historias» | ✅ |
| CP-UI-25 | Cobertura en el Panel docente | Docente | Panel docente → proyecto | Requerimientos con y sin historias | «2 de 3 con historias»; RNF-01 «Sin cubrir» | ✅ |

### Evidencias

**CP-UI-01 — Credenciales inválidas**
![CP-UI-01](capturas/p01_login_credenciales_invalidas.png)

**CP-UI-02 — Cuentas de prueba con el comando oculto**
![CP-UI-02a](capturas/04_cuentas_prueba_alumno.png)
![CP-UI-02b](capturas/04b_cuentas_prueba_docente.png)

**CP-UI-03 — Evaluación de una HU con criterios**
![CP-UI-03](capturas/06_resultado_evaluacion.png)

**CP-UI-04 — HU compuesta rechazada**
![CP-UI-04](capturas/11_resultado_historia_rechazada.png)

**CP-UI-05 — Historia vacía**
![CP-UI-05](capturas/p04_historia_vacia.png)

**CP-UI-06 — Modo por partes**
![CP-UI-06](capturas/08_modo_por_partes.png)

**CP-UI-07 — Comparación de similitud**
![CP-UI-07](capturas/13_resultado_comparacion.png)

**CP-UI-08 — Proyectos sin sesión**
![CP-UI-08](capturas/p05_proyectos_sin_sesion.png)

**CP-UI-09 — Crear proyecto**
![CP-UI-09](capturas/17_nuevo_proyecto.png)

**CP-UI-10 — Historias del proyecto evaluadas**
![CP-UI-10](capturas/15_proyectos_lista.png)

**CP-UI-11 — Detalle con valoración docente**
![CP-UI-11](capturas/19_detalle_historia.png)

**CP-UI-12 — Matriz de similitud**
![CP-UI-12](capturas/21_historias_parecidas.png)

**CP-UI-13 — Panel docente**
![CP-UI-13](capturas/22_panel_docente.png)

**CP-UI-14 — Valoración experta**
![CP-UI-14](capturas/24_valoracion_docente.png)

**CP-UI-15 — Bloqueo por inyección de prompt**
![CP-UI-15](capturas/25_bloqueo_seguridad.png)

**CP-UI-16 — Bloqueo por texto aleatorio**
![CP-UI-16](capturas/p02_bloqueo_texto_sin_sentido.png)

**CP-UI-17 — Revisión de bloqueos**
![CP-UI-17](capturas/26_bloqueos_seguridad_docente.png)

**CP-UI-18 — HTML incrustado (observación O-01)**
![CP-UI-18](capturas/p03_texto_con_html.png)

**CP-UI-19 — Accesibilidad y atajos**
![CP-UI-19a](capturas/29_accesibilidad.png)
![CP-UI-19b](capturas/30_atajos_teclado.png)

**CP-UI-26 — Led de la base de datos**
![CP-UI-26](capturas/31_led_base_datos.png)

**CP-UI-20 — Asistente IA**
![CP-UI-20](capturas/14_asistente_ia.png)

**CP-UI-21 — Alcance declarado en el Constructor y en la Guía**
![CP-UI-21a](capturas/05_evaluador_estudiante.png)
![CP-UI-21b](capturas/r6_alcance_guia.png)

**CP-UI-22 — Registrar un requerimiento**
![CP-UI-22a](capturas/r1_nuevo_requerimiento.png)
![CP-UI-22b](capturas/r4_requerimientos_docente.png)

**CP-UI-23 — Enlazar una historia a un requerimiento**
![CP-UI-23a](capturas/r2_enlazar_historia.png)
![CP-UI-23b](capturas/19_detalle_historia.png)

**CP-UI-24 — Requerimientos vistos por el estudiante**
![CP-UI-24](capturas/r3_requerimientos_estudiante.png)

**CP-UI-25 — Cobertura de requerimientos**
![CP-UI-25](capturas/r5_cobertura_requerimientos.png)

---

## 9. Pruebas del motor con el banco de HU

Se ejecutó el banco de 10 historias de [`PRUEBAS_EVALUACION_HU.md`](../PRUEBAS_EVALUACION_HU.md) contra `/api/v1/evaluate` con el script [`scripts/pruebas_banco_hu.mjs`](scripts/pruebas_banco_hu.mjs).

**Resultado: 7 de 10 historias quedan en la banda esperada.**

| ID | Caso | Banda esperada | Puntaje y banda obtenidos | Reglas disparadas (máx. 5) | Coincide |
|---|---|---|---|---|:-:|
| HU-01 | Consulta de calificaciones por corte | ✅ Aprobada (80-100) | 100 · Aprobada | — | ✅ |
| HU-02 | Registro de asistencia a tutorías | ✅ Aprobada (80-100) | 100 · Aprobada | — | ✅ |
| HU-03 | Descarga de horario en PDF | ❌ Rechazada / 🔶 Revisión | 58.75 · Rechazada | E001, EST005, CA001 | ✅ |
| HU-04 | Bloqueo de cuentas inactivas | 🔶 Requiere revisión | 87 · Aprobada | E005, E003 | ⚠️ |
| HU-05 | Alerta de entrega de informe | ❌ Rechazada | 58.75 · Rechazada | E002, EST005, CA001 | ✅ |
| HU-06 | Interfaz amigable y rápida | 🔶 Revisión / ❌ Rechazada | 43.92 · Rechazada | E005, C001, EST005, EST006, CA001 | ✅ |
| HU-07 | Envío de informes de práctica | 🔶 Requiere revisión | 61.08 · Requiere revisión | C002, EST005, CA001, C001 | ✅ |
| HU-08 | Calificación masiva y reportes | 🔶 Requiere revisión | 44.75 · Rechazada | E003, A001, A002, EST005, CA001 | ⚠️ |
| HU-09 | Solicitud de prórroga | 🔶 Requiere revisión | 71.75 · Requiere revisión | EST005, CA001 | ✅ |
| HU-10 | Recuperación de contraseña | 🔶 Requiere revisión | 94 · Aprobada | CA005 | ⚠️ |

**Análisis de las diferencias.** Las bandas esperadas del banco se definieron el 29 de octubre, antes de recalibrar la rúbrica v3 con el Gold Standard (sección 10). Las diferencias son:

- **HU-04 (falta el beneficio):** obtiene 87, Aprobada. El motor sí detecta E003 (falta el beneficio) y E005, pero la dimensión *estructura* pesa 13 % y los criterios Gherkin son completos, así que el puntaje no baja de 80. Ver O-05.
- **HU-08 (historia compuesta):** obtiene 44.75, Rechazada. Se esperaba *Requiere revisión*. El motor es **más estricto** que la expectativa porque suma A001 y A002 (épica) y E003. Es coherente con la calificación humana de la v3, que castiga fuerte la atomicidad.
- **HU-10 (Gherkin sin «Dado»):** obtiene 94, Aprobada. El motor detecta CA005 (falta la precondición), pero con un tope leve. Ver O-05.

---

## 10. Exactitud del evaluador frente al Gold Standard

Fuente: `DataSet/resultados/informe_recalibracion_v2.txt`. La etiqueta humana es la suma de los criterios INVEST (0–2) llevada a 0–100.

| Conjunto | HU | MAE | RMSE | Pearson | Spearman | Acierto de banda |
|---|---:|---:|---:|---:|---:|---:|
| v2 · 20 % de prueba (no visto en el ajuste) | 60 | **7.60** | 9.31 | **0.916** | 0.684 | **85.0 %** |
| v2 · 80 % de entrenamiento | 240 | 6.40 | 8.84 | 0.900 | 0.802 | 82.9 % |
| v1 · control | 300 | 5.87 | 9.12 | 0.910 | 0.855 | 78.3 % |

Frente a la rúbrica anterior (v2, 1.3.0), la v3 reduce el MAE de prueba de 11.69 a **7.60** y sube el acierto de banda de 73.3 % a **85.0 %**. Por dimensión (conjunto de prueba), el error más bajo está en *estructura* (MAE 3.33) y el más alto en *atomicidad* (MAE 10.83).

---

## 11. Pruebas de seguridad y estrés

Las pruebas adversarias se documentan en `REPORTE_PRUEBAS_ESTRES_HU-CHECK.txt`, se planificaron en `PLAN_CORRECCION_HALLAZGOS.txt` y su avance está en `AVANCE_CORRECCIONES.txt`. Hallazgos agrupados:

| Grupo | Ejemplos | Estado |
|---|---|---|
| **S** (seguridad, 12) | Escalada de privilegios en el registro, el estudiante se aprueba a sí mismo, bypass del blindaje vía Content-Type, evasión del rate limit con X-Forwarded-For, endpoints de IA sin autenticación | Corregidos; con regresión en `test_regresion_ataques.py` |
| **F** (funcionales, 12) | El sanitizador destruía texto legítimo, error 500 con JWT malformado, inyección de fórmulas en CSV, enumeración de recursos (403 frente a 404), paginación sin tope | Corregidos; con regresión |
| **N** (notas) | Uso opcional de Sentence Transformers | Documentado |

Durante esta ejecución también se comprobó en vivo:

- **Límite de cuerpo:** un cuerpo de 2 MB se rechaza con **413** (CP-API-06).
- **Pausa por abuso:** al repetir la batería de API varias veces se acumularon más de 5 bloqueos anónimos desde la misma IP en menos de 15 minutos. Desde ese momento el sistema respondió **429 `USUARIO_PAUSADO`** a las peticiones sin sesión de esa IP (`/evaluate`, `/auth/demo-login`, `/auth/register`) hasta que los bloqueos salieron de la ventana. Es el comportamiento esperado de `GUARD_MAX_BLOCKS` y `GUARD_WINDOW_MINUTES`.
- **Cabeceras OWASP:** presentes `X-Content-Type-Options`, `X-Frame-Options`, `Content-Security-Policy` y `Referrer-Policy` (CP-API-20).

Las mejoras pendientes están en `PENDIENTES_SEGURIDAD.txt`.

---

## 12. Observaciones y defectos

| ID | Severidad | Descripción | Evidencia | Recomendación |
|---|---|---|---|---|
| O-01 | Baja (visual) | Si la HU contiene etiquetas HTML (por ejemplo `<script>`), el motor las ignora y el puntaje es idéntico (71.75), pero el panel «Así leí tu historia» no resalta el rol porque marca las posiciones sobre el texto original con las etiquetas. | CP-UI-18 | Resaltar sobre el texto sanitizado o devolver las posiciones ajustadas. |
| O-02 | Baja (rendimiento) | El bundle JS de producción pesa 552 KB (149 KB con gzip) y Vite advierte que supera 500 KB. | `build_salida.txt` | Dividir el código con `import()` dinámico (modales, Panel docente, Guía). |
| O-03 | Informativa | 401 advertencias de depreciación en pytest, de dependencias como `python-jose` (`datetime.utcnow`). | `pytest_salida.txt` | Actualizar `python-jose` o migrar a `PyJWT`. |
| O-04 | Informativa (CI) | El workflow de CI solo se activa en `main` y `develop`, y la rama de trabajo es `master`. | `.github/workflows/ci.yml` | Publicar `main` o agregar `master` a los disparadores. |
| O-05 | Media (calibración) | Dos HU con un defecto estructural real quedan **Aprobadas**: HU-04 (sin beneficio, E003, 87 puntos) y HU-10 (Gherkin sin «Dado», CA005, 94 puntos). El motor detecta la regla, pero su tope no basta para bajar de 80. | Sección 9 | Revisar con el docente si E003 y CA005 deben poner un tope más bajo, recalibrar (`calibrar_rubrica.py`) y actualizar las bandas esperadas del banco. |

No se encontraron defectos que bloqueen la entrega.

---

## 13. Cómo repetir las pruebas

```powershell
# Backend (desde backend/, con .venv activado)
pytest
ruff check . ; ruff format --check .

# Frontend (desde frontend/)
npm run lint ; npm run test ; npx tsc --noEmit ; npm run build

# Funcionales (con backend en :8000 y frontend en :5173, desde la raíz del repositorio)
node docs/scripts/pruebas_api.mjs
node docs/scripts/pruebas_banco_hu.mjs
node docs/scripts/capturas.mjs        # regenera todas las capturas en docs/capturas/
```

> Los dos casos de la batería que provocan bloqueos (CP-API-03 y CP-API-04) usan una cuenta de estudiante dedicada, para que sus bloqueos no pausen la IP anónima. Aun así, si se ejecuta la batería más de dos veces en 15 minutos, esa cuenta queda pausada (429), que es el comportamiento esperado.
