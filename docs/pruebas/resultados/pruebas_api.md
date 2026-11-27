# Resultados de pruebas funcionales de API

Ejecutado: 27/11/2026, 4:05:25 p. m. · Base: `http://localhost:8010/api/v1`

**26 de 26 casos pasan.**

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
