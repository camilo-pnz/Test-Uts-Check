# Documentación de HU-CHECK UTS

| Documento | Para quién | Markdown | Word |
|---|---|---|---|
| Manual de usuario | Estudiantes y docentes | [MANUAL_USUARIO.md](MANUAL_USUARIO.md) | [word/MANUAL_USUARIO.docx](word/MANUAL_USUARIO.docx) |
| Documentación técnica | Desarrolladores y evaluadores | [DOCUMENTACION_TECNICA.md](DOCUMENTACION_TECNICA.md) | [word/DOCUMENTACION_TECNICA.docx](word/DOCUMENTACION_TECNICA.docx) |
| Plan y reporte de pruebas | Jurados y equipo | [PRUEBAS.md](PRUEBAS.md) | [word/PRUEBAS.docx](word/PRUEBAS.docx) |
| Correcciones del Scrum Master y plan del Sprint 8 | Director, Scrum Master y equipo | [CORRECCIONES_SCRUM_MASTER.md](CORRECCIONES_SCRUM_MASTER.md) | [word/CORRECCIONES_SCRUM_MASTER.docx](word/CORRECCIONES_SCRUM_MASTER.docx) |


**Despliegue gratuito (Hugging Face + Neon):** [DESPLIEGUE.md](DESPLIEGUE.md)

## Carpetas

- `capturas/`: capturas reales de la aplicación (1440 × 900) y diagramas (`d01`, `d02`).
- `pruebas/resultados/`: salidas originales de pytest, Vitest, Ruff, ESLint, tsc y build, más los resultados de las pruebas funcionales.
- `scripts/`:
  - `capturas.mjs`: regenera las capturas con Playwright.
  - `pruebas_api.mjs`: pruebas funcionales de la API.
  - `pruebas_banco_hu.mjs`: ejecuta el banco de 10 HU.
  - `diagramas.html`: fuente de los diagramas.
  - `md_a_docx.py`: convierte los `.md` a Word.

## Regenerar los documentos Word

```powershell
python docs/scripts/md_a_docx.py docs/MANUAL_USUARIO.md docs/DOCUMENTACION_TECNICA.md docs/PRUEBAS.md docs/CORRECCIONES_SCRUM_MASTER.md
```
