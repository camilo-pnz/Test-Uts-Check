// Alcance declarado de HU-CHECK UTS (Sprint 8, corrección C-01 del Scrum Master).
// Lo muestran el Constructor (resumen) y la Guía (versión completa): una sola fuente de texto.

export const ALCANCE_HACE: string[] = [
  'Ayuda a escribir historias de usuario con la forma «Como… quiero… para…».',
  'Permite escribir criterios de aceptación en formato Gherkin (Dado / Cuando / Entonces).',
  'Evalúa la calidad de cada historia con INVEST y da un puntaje, una banda y sugerencias.',
  'Detecta historias repetidas o muy parecidas dentro del Producto Backlog.',
  'Permite que el docente registre requerimientos, valore las historias y vea métricas del grupo.',
]

export const ALCANCE_NO_HACE: string[] = [
  'No gestiona sprints, tableros ni tiempos del equipo (no reemplaza a Jira o Trello).',
  'No estima puntos de historia ni tiempos de desarrollo.',
  'No genera código, diseños ni casos de prueba ejecutables.',
  'No reemplaza la nota del docente: la valoración oficial siempre es la suya.',
  'No depende de la IA: el asistente es opcional y la evaluación oficial la hace el motor de reglas.',
  'No evalúa historias escritas en idiomas distintos del español.',
]

/** Versión corta para el Constructor: las primeras ideas de cada lista. */
export const ALCANCE_RESUMEN_HACE = ALCANCE_HACE.slice(0, 3)
export const ALCANCE_RESUMEN_NO_HACE = ALCANCE_NO_HACE.slice(0, 4)
