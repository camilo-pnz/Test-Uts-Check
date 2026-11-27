# PRODUCT.md

> Contexto del producto para el diseño. Las partes marcadas con (supuesto) se infirieron de CLAUDE.md y de la conversación; confirmar o corregir.

## Qué es
HU-CHECK UTS evalúa la calidad de historias de usuario (HU) en proyectos de software. Es el Trabajo de Grado UTS 2026-2. Motor NLP en español (rúbrica con 5 dimensiones: estructura, claridad, atomicidad, estimabilidad, criterios de aceptación) y frontend React/Vite.

## Modo de diseño
**Operate** (herramienta de tarea). La personalidad vive en tipografía, color, espacio y voz, no en decoración.

## Usuarios
- **Estudiante** (supuesto: principiante o intermedio en historias de usuario): escribe una HU, entiende por qué obtuvo ese puntaje y la mejora.
- **Docente**: revisa proyectos y HU, da retroalimentación, atiende reclamos de seguridad.

## Prioridad de vistas (confirmado)
1. **Evaluador independiente** (`PlaygroundView`): la pantalla principal, la que más se muestra y se usa.
2. **Panel docente** (`TeacherDashboard`, revisión y reclamos de seguridad).
El resto (proyectos, guía, comparador semántico) se adapta después a la misma dirección.

## Propósito de la experiencia
El puntaje es el comienzo de una conversación, no un veredicto. Cada pantalla ayuda a mejorar la HU, no solo a juzgarla.

## Dirección elegida: identidad institucional UTS
(«Tinta y calma» se implementó y se descartó por sentirse robótica.)
- Adapta la estética de uts.edu.co: verde oscuro `#132F20`, verde escudo `#34531F`, verde limón `#C3D730`, papel `#FBF8F3`. Sin barra de servicios ni enlaces institucionales.
- Tema oscuro por defecto (verdes casi negros, limón como color de acción); claro y alto contraste (negro, blanco, amarillo) como alternativas.
- Raleway 800 para títulos y controles, Source Sans 3 para el texto. Logo UTS en la cabecera; el apartado activo se subraya con limón.
- Contenido en tarjetas de esquinas de 16 px con sombra suave.
- Un solo botón flotante de accesibilidad en la esquina inferior izquierda: tema, tamaño del texto, alto contraste y atajos.
- Resultado: banda, puntaje grande, escala con umbrales 60/80, veredicto en palabras («Casi lista.»), la historia con marcatextos (quién, qué, para qué), máximo 3 mejoras con «Sube hasta N puntos», detalle plegado.
- Voz cercana: «uteísta», frases cortas, sin jerga del motor en primer plano.

## Voz y textos
Español, tono humano y paciente. Ejemplo: «Esta historia casi está lista. Falta aclarar el beneficio.» Sin jerga de sistema.

## Se abandona
Verde neón, modo oscuro azul pizarra, las ~20 escalas de color remapeadas, degradados oscuros, chips de color por doquier y badges de sprint que compiten con el contenido.

## Antirreferencias
Dashboard técnico genérico; estética corporativa fría; gamificación infantil; papelería recargada.

## Restricciones
- Accesibilidad (confirmado): se mantienen los atajos de teclado actuales (`AccessibilityShortcutsModal`, `FloatingAccessibility`), adaptándolos o cambiándolos si el nuevo diseño lo requiere. Debe existir un **modo de alto contraste** como tema propio, además del tema crema y del oscuro cálido. Contraste suficiente, no depender solo del color para las bandas (añadir forma o icono) y foco visible.
- Se mantienen las reglas de sprint de `.agents/rules/frontend_sprints.md` (badge en Navbar, pie en App, roadmap, presets del Playground, GuideView).
- Verificación: `npx tsc --noEmit`, `npm run lint`, `npm run test`, `npm run build`.
