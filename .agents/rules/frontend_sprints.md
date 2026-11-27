# Regla de Desarrollo: Sincronización Obligatoria de Frontend en cada Sprint

## Principio
En el proyecto **HU-CHECK UTS**, ningún Sprint se da por completado únicamente a nivel de backend o consola. Cada vez que se culmine un sprint, el **Frontend web debe actualizarse inmediatamente** para permitir que estudiantes, docentes y evaluadores prueben e interactúen con las nuevas funcionalidades de manera intuitiva y visual.

## Checklist de Cierre de Sprint en Frontend
Al finalizar cada Sprint según la hoja de ruta:
1. **Indicador de Sprint y Versión:**
   - Actualizar el pie de página (`App.tsx`) con el número de sprint y su entregable.
   - Mantener sincronizado el endpoint `/api/health` con el número y título del sprint activo.
   - La barra de navegación (`Navbar.tsx`) ya no muestra el sprint: muestra el led de estado de la base de datos (`base_datos` del health). El modal de hoja de ruta se retiró en el Sprint 8.
2. **Visualización de Capacidades Nuevas:**
   - Incorporar en el `EvaluationDashboard.tsx` o en los paneles correspondientes los nuevos indicadores (p. ej. explicabilidad de puntajes, métricas, sugerencias o análisis semántico).
3. **Presets y Ejemplos de Prueba Rápida:**
   - Agregar en `PlaygroundView.tsx` botones de 1 clic con ejemplos representativos de las nuevas reglas o características agregadas en el sprint.
4. **Guía Metodológica / Documentación en Vivo:**
   - Mantener actualizada la pestaña `GuideView.tsx` con las definiciones, pesos y catálogos vigentes.
5. **Verificación de Calidad:**
   - Ejecutar `npx tsc --noEmit` y `npm run build` para asegurar 0 errores tipográficos o de empaquetado.
   - Verificar la conectividad end-to-end contra la API de FastAPI.
