# Correcciones de la revisión con el Scrum Master

**Proyecto:** HU-CHECK UTS · Trabajo de Grado UTS
**Versión revisada:** 0.7.0
**Fecha:** 27 de noviembre de 2026
**Participantes:** _[estudiante]_ y _[Scrum Master]_

---

## 1. Contexto

En la revisión del proyecto, el Scrum Master dio una breve clase de Scrum y sugirió algunos ajustes. Este documento los deja por escrito, junto con un plan sencillo para aplicarlos en el siguiente sprint.

> **Estado (27 de noviembre de 2026):** las cuatro correcciones ya están **implementadas** en la versión 0.8.0 (Sprint 8). El detalle está en la sección 7.

## 2. Advertencia sobre el alcance

La observación principal fue que **el alcance del proyecto no estaba escrito en ninguna parte**. Se podía deducir del código, pero no había un texto que dijera claramente qué hace la herramienta y qué no.

En Scrum, el alcance queda claro cuando se escriben el objetivo del producto y el Product Backlog. Sin eso, es fácil que el proyecto crezca más de la cuenta o que no se sepa si una idea nueva le corresponde.

## 3. Correcciones

### C-01. Declarar el alcance en el Constructor

Agregar en la pestaña del Constructor un texto corto con lo que la herramienta hace y lo que no. No se trata de quitar funciones.

**Hace:**
- Ayuda a escribir historias de usuario con la forma *Como… quiero… para…*.
- Permite escribir criterios de aceptación en formato Gherkin.
- Evalúa la calidad de la historia con INVEST y da un puntaje, una banda y sugerencias.
- Detecta historias repetidas dentro del backlog.
- Permite que el docente valore las historias y defina requerimientos.

**No hace:**
- No gestiona sprints, tableros ni tiempos del equipo.
- No estima puntos de historia.
- No reemplaza la nota del docente.
- No depende de la IA: el asistente es opcional.

### C-02. Cambiar «Evaluador» por «Constructor»

La pestaña no solo evalúa: ayuda a construir la historia. Solo cambia el nombre que ve el usuario.

### C-03. Cambiar «Proyectos y épicas» por «Producto Backlog»

Así el nombre coincide con el vocabulario de Scrum: cada proyecto es el backlog de un producto.

### C-04. Requerimientos definidos por el docente

Hoy el docente solo puede agregar criterios de aceptación. La idea es que también pueda registrar **requerimientos del proyecto**, para que el estudiante los desglose en historias de usuario.

El flujo quedaría así:

1. El docente registra los requerimientos del proyecto.
2. El estudiante escribe una o varias historias por cada requerimiento.
3. El docente ve qué requerimientos ya tienen historias y cuáles faltan.

## 4. Plan de trabajo (Sprint 8)

| Orden | Tarea | Tiempo aprox. |
|:-:|---|:-:|
| 1 | Escribir el texto de alcance y mostrarlo en el Constructor (C-01) | 3 h |
| 2 | Cambiar los nombres de las dos pestañas (C-02 y C-03) | 4 h |
| 3 | Agregar los requerimientos del docente y enlazarlos con las historias (C-04) | 16–20 h |
| 4 | Probar todo y actualizar el manual y las capturas | 4 h |

Las tareas 1 y 2 son rápidas y se pueden entregar primero. La tarea 3 es la más grande y se hará con calma, primero el backend con sus pruebas y luego la interfaz.

Una tarea se da por terminada cuando funciona, pasa las pruebas y queda reflejada en el manual.

## 5. Pendiente por confirmar (antes de implementar)

- Que el Scrum Master apruebe el texto de alcance.
- El nombre exacto: «Producto Backlog», «Product Backlog» o «Backlog del Producto».
- Si enlazar cada historia a un requerimiento será obligatorio u opcional.

## 6. Decisiones tomadas al implementar

- El texto de alcance se implementó tal como aparece en la sección 3; si el Scrum Master pide cambios, basta con editar `frontend/src/alcance.ts`.
- Se usó el nombre «Producto Backlog», tal como se pidió.
- Enlazar una historia a un requerimiento quedó **opcional**, para no afectar las historias que ya existían.

## 7. Implementación (Sprint 8, versión 0.8.0)

| Corrección | Qué se hizo |
|---|---|
| C-01 | El Constructor muestra el bloque «Qué hace y qué no hace el Constructor»; la Guía INVEST abre con la sección «Alcance de HU-CHECK UTS». |
| C-02 | La pestaña se llama «Constructor» y el título de la vista es «Constructor de historias». |
| C-03 | La pestaña y la vista se llaman «Producto Backlog». |
| C-04 | El docente registra requerimientos (RF / RNF, prioridad, descripción); el estudiante elige qué requerimiento desglosa cada historia; el Panel docente muestra la cobertura; los reportes incluyen la columna «Requerimiento». |

Se agregaron una migración de base de datos, 15 pruebas automáticas de backend y 2 de interfaz, y se actualizaron el manual, la documentación técnica y las pruebas.

## 8. Firmas

| Rol | Nombre | Firma | Fecha |
|---|---|---|---|
| Estudiante | | | |
| Scrum Master | | | |
| Director | | | |
