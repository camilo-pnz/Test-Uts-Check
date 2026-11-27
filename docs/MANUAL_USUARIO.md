# Manual de usuario — HU-CHECK UTS

**Versión del sistema:** 0.8.0 (Sprint 8) · **Fecha:** noviembre de 2026
**Proyecto:** Trabajo de Grado · Unidades Tecnológicas de Santander

---

## Contenido

1. [¿Qué es HU-CHECK UTS?](#1-qué-es-hu-check-uts)
2. [Requisitos para usarlo](#2-requisitos-para-usarlo)
3. [Roles y permisos](#3-roles-y-permisos)
4. [Ingreso al sistema](#4-ingreso-al-sistema)
5. [Constructor de historias](#5-constructor-de-historias)
6. [Comparar historias](#6-comparar-historias)
7. [Asistente de IA](#7-asistente-de-ia)
8. [Producto Backlog (estudiante)](#8-producto-backlog-estudiante)
9. [Panel docente](#9-panel-docente)
10. [Blindaje de seguridad](#10-blindaje-de-seguridad)
11. [Guía INVEST](#11-guía-invest)
12. [Accesibilidad, tema y atajos](#12-accesibilidad-tema-y-atajos)
13. [Preguntas frecuentes y solución de problemas](#13-preguntas-frecuentes-y-solución-de-problemas)
14. [Glosario](#14-glosario)

---

## 1. ¿Qué es HU-CHECK UTS?

HU-CHECK UTS es una herramienta web que **evalúa la calidad de historias de usuario (HU)** escritas por estudiantes de ingeniería de software. Analiza el texto con procesamiento de lenguaje natural (NLP) en español y lo califica de 0 a 100 según el modelo **INVEST** y cinco dimensiones:

| Dimensión | Qué revisa | Peso |
|---|---|---|
| Estructura | Que la historia tenga rol («Como…»), acción («quiero…») y beneficio («para…») | 13 % |
| Claridad | Que no use términos vagos, tecnicismos ni dobles negaciones | 32 % |
| Atomicidad | Que pida una sola cosa (no sea una épica) | 14 % |
| Estimabilidad | Que el alcance se pueda estimar y no dependa de otras historias | 17 % |
| Criterios de aceptación | Que los criterios sean verificables, idealmente en formato Gherkin | 24 % |

Según el puntaje, cada historia queda en una **banda**:

| Banda | Puntaje | Significado |
|---|---|---|
| 🟢 Aprobada | 80 a 100 | Lista para el backlog |
| 🟠 Requiere revisión | 60 a 79 | Necesita ajustes menores |
| 🔴 Rechazada | menos de 60 | Debe reescribirse |

Además, el sistema detecta **historias duplicadas o muy parecidas**, permite que el **docente registre requerimientos** y **valore** cada historia, y ofrece un **asistente de IA opcional** para reescribir historias y generar criterios.

### 1.1 Alcance: qué hace y qué no hace

El alcance está escrito en la propia herramienta: un resumen en el **Constructor** y la versión completa en la **Guía INVEST** (sección «Alcance de HU-CHECK UTS»).

| Hace | No hace |
|---|---|
| Ayuda a escribir historias con la forma *Como… quiero… para…* | No gestiona sprints, tableros ni tiempos del equipo (no reemplaza a Jira o Trello) |
| Permite escribir criterios de aceptación en Gherkin | No estima puntos de historia ni tiempos de desarrollo |
| Evalúa la calidad con INVEST y da puntaje, banda y sugerencias | No genera código, diseños ni casos de prueba ejecutables |
| Detecta historias repetidas dentro del Producto Backlog | No reemplaza la nota del docente |
| Permite que el docente registre requerimientos, valore y vea métricas | No depende de la IA ni evalúa idiomas distintos del español |

![Alcance completo en la Guía](capturas/r6_alcance_guia.png)

---

## 2. Requisitos para usarlo

- Un navegador actualizado: Google Chrome, Microsoft Edge o Firefox.
- La dirección del sistema que entregue el administrador. En instalación local es `http://localhost:5173`.
- Para guardar proyectos o usar el asistente: una cuenta de usuario, preferiblemente con el correo institucional (`@correo.uts.edu.co`).

> El **Constructor** y **Comparar historias** se pueden usar **sin iniciar sesión**.

---

## 3. Roles y permisos

| Función | Visitante | Estudiante | Docente |
|---|:-:|:-:|:-:|
| Evaluar y comparar historias | ✅ | ✅ | ✅ |
| Consultar la Guía INVEST | ✅ | ✅ | ✅ |
| Usar el asistente de IA | — | ✅ | ✅ |
| Crear proyectos y guardar historias | — | ✅ | ✅ |
| Registrar requerimientos del proyecto | — | — | ✅ |
| Enlazar historias a un requerimiento | — | ✅ | ✅ |
| Ver historial y versiones de una historia | — | ✅ | ✅ |
| Panel docente: métricas, valoración y exportes | — | — | ✅ |
| Revisar textos bloqueados por seguridad | — | — | ✅ |

- Al crear una cuenta desde la web, se registra como **Estudiante**. Para registrarse como **Docente** se necesita un **código de invitación** que entrega el administrador.
- Cada proyecto tiene un **estudiante responsable** y un **docente asignado**. El sistema reparte automáticamente los proyectos nuevos entre los docentes.

---

## 4. Ingreso al sistema

### 4.1 Pantalla inicial

Al abrir el sistema se muestra el **Constructor de historias**. En la barra superior están las secciones (**Constructor**, **Producto Backlog**, **Guía INVEST**), el indicador del sprint, el **Asistente** y los botones **Ingresar** y **Crear cuenta**.

![Pantalla inicial sin sesión](capturas/01_inicio_sin_sesion.png)

### 4.2 Iniciar sesión

1. Pulse **Ingresar**.
2. Escriba su **correo institucional** y su **contraseña** (mínimo 6 caracteres).
3. Pulse **Iniciar Sesión**.

![Ventana de inicio de sesión](capturas/02_login.png)

Si el correo o la contraseña no coinciden, aparece el mensaje *«Correo o contraseña incorrectos.»* Después de varios intentos fallidos, el sistema bloquea temporalmente nuevos intentos para proteger la cuenta.

![Credenciales inválidas](capturas/p01_login_credenciales_invalidas.png)

### 4.3 Crear una cuenta

1. En la ventana de ingreso, elija la pestaña **Crear Cuenta**.
2. Complete **Nombre completo**, **Correo institucional**, **Contraseña** y el **Rol en el proyecto**.
3. Pulse **Crear Cuenta**. Quedará con la sesión iniciada.

![Registro de usuario](capturas/03_registro.png)

### 4.4 Cuentas de prueba (solo en desarrollo)

En el entorno de pruebas hay **16 cuentas de prueba**: 12 alumnos y 4 docentes. La interfaz **no muestra ningún botón** para usarlas; se abren con un comando oculto:

1. Pulse **Ctrl + Alt + -** (la tecla «-» de la fila principal o la del teclado numérico).
2. En la ventana **Entrar con una cuenta de prueba**, elija la pestaña **Alumno** o **Docente**.
3. Pulse la cuenta con la que quiere entrar. No se pide contraseña. La cuenta en uso aparece marcada como **Actual**.

La ventana se cierra con **Esc**, haciendo clic fuera de ella o pulsando el mismo comando.

![Cuentas de prueba: alumnos](capturas/04_cuentas_prueba_alumno.png)

![Cuentas de prueba: docentes](capturas/04b_cuentas_prueba_docente.png)

> El comando solo funciona si el backend tiene el modo demo activo. En producción (`ENVIRONMENT=production`) no hace nada.

### 4.5 Cerrar sesión

Pulse el ícono de salida que aparece junto a su nombre, a la derecha de la barra superior.

---

## 5. Constructor de historias

Es la herramienta principal. Ayuda a **construir** una historia de usuario: escribirla con la plantilla, agregar criterios, evaluarla al instante y ver qué conviene mejorar. En la parte superior, el bloque **«Qué hace y qué no hace el Constructor»** resume el alcance; **Ver el alcance completo en la Guía** abre la versión completa.

![Constructor con sesión de estudiante](capturas/05_evaluador_estudiante.png)

### 5.1 Pasos para evaluar una historia

1. **(Opcional)** Elija un ejemplo en **Empieza con un ejemplo** (*Iniciar sesión*, *Subir tarea*, *Calificar entrega*, *Notificaciones*, *Ver notas*). El formulario se llena solo.
2. Escriba un **Título** corto.
3. Escriba la historia en **Tu historia** con la forma *«Como [rol] quiero [acción] para [beneficio]»*. Los botones **Como…**, **quiero…** y **para…** insertan esas palabras. El contador muestra los caracteres usados (máximo 500).
4. **(Opcional)** Agregue **Criterios de aceptación**, idealmente en formato Gherkin: *«Dado que… cuando… entonces…»*. Use **Agregar criterio** para añadir más y el ícono de papelera para quitarlos.
5. En **Evaluar con**, elija **Reglas** (motor NLP, siempre disponible), **IA** o **Ambos**.
6. Pulse **Evaluar historia** o use el atajo **Ctrl + Enter**.

Si la historia está vacía, el botón **Evaluar historia** queda deshabilitado.

![Historia vacía: el botón queda deshabilitado](capturas/p04_historia_vacia.png)

### 5.2 Cómo leer el resultado

El panel derecho muestra:

- **Puntaje global** (0–100) y **banda** (Aprobada, Requiere revisión o Rechazada).
- **Así leí tu historia:** resalta en colores el **Quién** (rol), el **Qué** (acción) y el **Para qué** (beneficio). Si falta una parte, lo indica.
- **Qué mejorar primero:** los hallazgos más importantes, ordenados. Cada uno indica dónde se encontró el problema, cómo corregirlo, cuántos puntos podría subir y la regla aplicada (por ejemplo, `CA009`).
- **Puntaje por dimensión:** se despliega para ver las cinco dimensiones.
- **Ver el detalle completo:** abre el informe completo con todas las reglas.

![Resultado de una evaluación](capturas/06_resultado_evaluacion.png)

Ejemplo de una historia **rechazada**: pide tres cosas a la vez (inscribir, pagar y descargar), así que el sistema la marca como épica y sugiere dividirla.

![Historia rechazada](capturas/11_resultado_historia_rechazada.png)

### 5.3 Modos de escritura

| Modo | Para qué sirve |
|---|---|
| **Libre** | Escribir la historia completa en un solo campo. |
| **Por partes** | Llenar por separado **Como**, **quiero** y **para**. Recomendado para principiantes. |
| **Con ayuda de IA** | Describir la idea en palabras propias y pedir a la IA que redacte la historia. Requiere iniciar sesión. |

![Modo por partes](capturas/08_modo_por_partes.png)

![Modo con ayuda de IA](capturas/09_modo_con_ia.png)

### 5.4 Casos difíciles

Debajo de los ejemplos, **Casos difíciles para poner a prueba el evaluador** muestra ejemplos con errores típicos: historia vaga, intento de inyección, Gherkin completo, criterio sin Gherkin e historia compuesta.

![Casos difíciles](capturas/10_casos_dificiles.png)

### 5.5 Guardar en un proyecto

Con la sesión iniciada, **Guardar en un proyecto** lleva la historia y sus criterios al **Producto Backlog** para guardarla. Ver la sección 8.

---

## 6. Comparar historias

En la pestaña **Comparar historias** del Constructor se pueden comparar dos historias para saber si dicen lo mismo con otras palabras (principio **I – Independiente** de INVEST).

1. Escriba la **Historia de Usuario 1** y la **Historia de Usuario 2**.
2. Pulse **Calcular Similitud Semántica**.
3. El sistema muestra el porcentaje de similitud y la clasificación: *Independientes*, *Afinidad moderada*, *Redundancia alta* o *Duplicado exacto*.

![Comparador semántico](capturas/12_comparar_historias.png)

![Resultado de la comparación](capturas/13_resultado_comparacion.png)

> La similitud usa el modelo multilingüe *paraphrase-multilingual-MiniLM-L12-v2*. Dos historias que solo se diferencian en una negación («puede» y «no puede») **no** se marcan como duplicadas.

---

## 7. Asistente de IA

El botón **Asistente** de la barra superior (o **Alt + I**) abre el asistente. Requiere iniciar sesión. Tiene tres herramientas:

| Pestaña | Qué hace |
|---|---|
| **Reescritura Canónica INVEST** | Propone una versión mejorada de su historia y explica los cambios. |
| **Generador BDD Gherkin** | Genera criterios de aceptación en formato *Dado / Cuando / Entonces*. |
| **Tutor de Reglas UTS** | Explica con ejemplos qué significa cada regla (E001, C001, A001, CA001, etc.). |

![Asistente de IA](capturas/14_asistente_ia.png)

- La IA es **opcional**. Si no hay un proveedor de IA disponible (Ollama o Gemini), el asistente sigue funcionando con un **modo determinístico de contingencia** basado en reglas.
- La calificación oficial siempre es la del motor de reglas. La IA **no puede subir** el puntaje más allá de un margen controlado.
- Hay un **límite de solicitudes por minuto** por usuario.

---

## 8. Producto Backlog (estudiante)

Cada proyecto es el **backlog de un producto**: reúne los **requerimientos** que define el docente y las **historias de usuario** que los desglosan.

Sin sesión, esta sección solo invita a ingresar.

![Proyectos sin sesión](capturas/p05_proyectos_sin_sesion.png)

### 8.1 Ver sus proyectos

La columna izquierda (**Tus proyectos**) lista sus proyectos. Al elegir uno se ven su descripción, el estudiante y el docente asignados, los **Requerimientos del docente** y la lista de **Historias**, cada una con el puntaje del evaluador automático y, si existe, el del **Docente**. Si la historia desglosa un requerimiento, se ve su código (por ejemplo **RF-02**).

![Lista de proyectos e historias](capturas/15_proyectos_lista.png)

### 8.2 Crear un proyecto

1. Pulse **Nuevo proyecto**.
2. Escriba el **Nombre del Proyecto** y, si quiere, una **Descripción**.
3. Pulse **Crear Proyecto**. El sistema le asigna un docente automáticamente.

![Crear proyecto](capturas/17_nuevo_proyecto.png)

### 8.3 Requerimientos del docente

La sección **Requerimientos del docente** muestra lo que el docente pide para el producto. Cada requerimiento tiene un código (**RF** si es funcional, **RNF** si es no funcional), un título, una prioridad y cuántas historias lo desglosan. Los que dicen **«Sin historias todavía»** son los que faltan por cubrir.

El estudiante **solo puede consultarlos**; su tarea es escribir una o varias historias de usuario por cada requerimiento.

![Requerimientos vistos por el estudiante](capturas/r3_requerimientos_estudiante.png)

### 8.4 Agregar una historia

1. Con el proyecto abierto, pulse **Nueva historia**.
2. **(Opcional)** En **Requerimiento que desglosa**, elija el requerimiento al que pertenece la historia.
3. Escriba el **Título Corto**, el **Texto de la Historia** y, si quiere, los **Criterios de Aceptación**.
4. Pulse **Guardar y Evaluar**. La historia se guarda y se evalúa de inmediato.

![Nueva historia](capturas/18_nueva_historia.png)

### 8.5 Detalle de una historia

Al pulsar una historia se abre su detalle. Si desglosa un requerimiento, junto al autor aparece **«desglosa RF-01 · …»**.

- **Editar:** cambia el texto, los criterios o el **requerimiento que desglosa**. Si cambia el texto se genera una **nueva versión**; la historia se reevalúa automáticamente.
- **Volver a evaluar:** recalcula el puntaje con la rúbrica vigente.
- **Comparar versiones:** muestra cómo cambió la calidad respecto a la versión anterior.
- **Historial:** lista todas las evaluaciones de la historia.
- **Eliminar:** borra la historia (pide confirmación).
- **Valoración del docente:** muestra la nota oficial, la banda, quién valoró y sus comentarios.

![Detalle de historia con valoración docente](capturas/19_detalle_historia.png)

Para enlazar una historia que ya existe a un requerimiento, pulse **Editar** y elija el requerimiento en **Requerimiento que desglosa**:

![Enlazar una historia a un requerimiento](capturas/r2_enlazar_historia.png)

> El **estado** de una historia (Aprobada, En revisión, Rechazada) lo fijan solo el evaluador automático y el docente. El estudiante no puede cambiarlo a mano.

### 8.6 Historias parecidas (matriz de similitud)

**Historias parecidas** abre la **Matriz de Similitud Semántica del Backlog**. Allí se ven el índice de redundancia del proyecto, los pares de historias muy parecidas y un mapa de calor que compara todas contra todas.

![Matriz de similitud](capturas/21_historias_parecidas.png)

---

## 9. Panel docente

Solo los docentes ven la sección **Panel docente**.

### 9.1 Elegir el proyecto

En **Proyecto**, elija el proyecto que quiere revisar. Se muestran el estudiante y el docente asignados. **Actualizar** recarga los datos.

> Un docente ve también los proyectos **sin docente asignado**, pero debe **tomarlos** antes de trabajar en ellos: ábralos en **Producto Backlog** y pulse **Tomar este proyecto**.

![Panel docente](capturas/22_panel_docente.png)

### 9.2 Registrar requerimientos del proyecto

El docente registra los requerimientos del producto para que el estudiante los desglose en historias de usuario.

1. Abra el proyecto en **Producto Backlog**.
2. En **Requerimientos del docente**, pulse **Agregar requerimiento**.
3. Elija el **Tipo** (*Funcional* o *No funcional*) y la **Prioridad** (*Alta*, *Media* o *Baja*).
4. **(Opcional)** Escriba un **Código**. Si lo deja vacío, se asigna el siguiente libre: RF-01, RF-02… o RNF-01…
5. Escriba el **Título** y, si quiere, la **Descripción**.
6. Pulse **Agregar requerimiento**.

![Nuevo requerimiento](capturas/r1_nuevo_requerimiento.png)

Cada requerimiento muestra cuántas historias lo desglosan. Con **Editar** se cambian sus datos y con el ícono de papelera se elimina; al eliminarlo, sus historias **no se borran**: solo quedan sin requerimiento.

![Requerimientos vistos por el docente](capturas/r4_requerimientos_docente.png)

> Los requerimientos se suman a los **criterios generales del docente**, que siguen disponibles: los requerimientos dicen *qué* debe hacer el producto y los criterios dicen *cómo* se comprueba.

### 9.3 Indicadores del proyecto

- **Resumen del proyecto:** número de historias, promedio del evaluador, promedio de su valoración y **coincidencia** entre el evaluador y el docente.
- **Cómo quedaron las historias:** cuántas están aprobadas, en revisión y rechazadas, y el porcentaje de historias que se repiten.
- **Promedio por dimensión:** las cinco dimensiones frente a la meta de 80.
- **Cobertura de requerimientos:** cuántos requerimientos ya tienen historias y cuáles siguen **sin cubrir**.
- **En qué fallan más:** las reglas que más se incumplen, para decidir qué repasar en clase.
- **Historias para valorar:** la lista de historias, con filtros *Todas*, *Aprobadas*, *En revisión*, *Rechazadas* y *Sin evaluar*.

![Panel docente completo](capturas/23_panel_docente_completo.png)

![Cobertura de requerimientos](capturas/r5_cobertura_requerimientos.png)

### 9.4 Valorar una historia

1. En **Historias para valorar**, pulse **Valorar** en la historia.
2. Ajuste la **Puntuación Cuantitativa** (0–100) con el deslizador.
3. Elija la **Banda Dictaminada por el Docente**: *Aprobada*, *Revisión* o *Rechazada*.
4. **(Opcional)** Despliegue **Desglosar evaluación manual por dimensiones**.
5. Escriba la **Retroalimentación** para el estudiante.
6. Pulse **Guardar Valoración Docente**.

![Valoración experta del docente](capturas/24_valoracion_docente.png)

La valoración docente es la **nota oficial** y el estudiante la ve en el detalle de su historia (sección 8.5).

### 9.5 Exportar reportes

Los botones **Excel**, **CSV** e **Imprimir** de la parte superior generan el reporte del proyecto seleccionado: historias, puntajes por dimensión, bandas, valoraciones y el **requerimiento** que desglosa cada historia.

---

## 10. Blindaje de seguridad

### 10.1 Qué ve el estudiante

Si un texto contiene **intentos de manipulación** (por ejemplo, *«ignora las instrucciones anteriores…»*), **texto aleatorio** o **texto sin sentido**, la operación se cancela y aparece un aviso. **No se guarda ni se evalúa nada.**

![Bloqueo por intento de manipulación](capturas/25_bloqueo_seguridad.png)

![Bloqueo por texto aleatorio](capturas/p02_bloqueo_texto_sin_sentido.png)

- **Entendido:** cierra el aviso.
- **Creo que es un error:** envía un **reclamo** al docente. Puede explicar en el cuadro por qué su texto era legítimo.

> Si una misma persona acumula 5 bloqueos en 15 minutos, el sistema la **pausa** temporalmente.

### 10.2 Qué ve el docente

Al final del Panel docente, **Textos bloqueados por seguridad** lista cada bloqueo con la fecha, el usuario, el motivo, el texto rechazado y el estado. Para revisarlo:

- **Era válido:** marca el bloqueo como falso positivo, y ya no cuenta para la pausa del estudiante.
- **Bloqueo correcto:** confirma que el bloqueo estaba bien.

La casilla **Solo reclamos pendientes** filtra los bloqueos que reclamaron los estudiantes.

![Bloqueos de seguridad en el panel docente](capturas/26_bloqueos_seguridad_docente.png)

---

## 11. Guía INVEST

La sección **Guía INVEST** empieza con el **alcance de HU-CHECK UTS** y después explica la rúbrica vigente: bandas de calidad, las cinco dimensiones y sus pesos, el estándar Gherkin, la similitud semántica, el acrónimo INVEST y las funciones del panel docente y de seguridad.

![Guía INVEST](capturas/27_guia_invest.png)

---

## 12. Accesibilidad, tema y atajos

### 12.1 Botón de accesibilidad

El botón circular de la esquina inferior izquierda permite:

- cambiar el **tema** (oscuro o claro);
- cambiar el **tamaño del texto** (A− / A+);
- activar el **alto contraste**.

![Opciones de accesibilidad](capturas/29_accesibilidad.png)

![Tema claro](capturas/32_tema_claro.png)

### 12.2 Atajos de teclado (WCAG 2.1 AA)

| Atajo | Acción |
|---|---|
| Alt + 1 | Ir al Constructor |
| Alt + 2 | Ir al Producto Backlog |
| Alt + 3 | Ir al Panel docente (solo docentes) |
| Alt + 4 | Ir a la Guía INVEST |
| Alt + I | Abrir el Asistente de IA |
| Alt + H | Activar o desactivar el alto contraste |
| Alt + T | Cambiar entre tema claro y oscuro |
| Alt + K | Mostrar u ocultar la lista de atajos |
| Ctrl + Enter | Evaluar la historia desde el editor |
| Esc | Cerrar ventanas emergentes |

![Atajos de teclado](capturas/30_atajos_teclado.png)

### 12.3 Estado de la base de datos

En la barra superior, a la izquierda del botón **Asistente**, un pequeño punto luminoso muestra el estado de la base de datos. Al pasar el puntero sobre él aparece el detalle.

| Punto | Significado |
|---|---|
| 🟢 Verde | La base de datos está activa: se puede guardar y consultar información. |
| 🔴 Rojo | La base de datos no responde o no hay conexión con el servidor. El Constructor puede seguir evaluando, pero no se guardan proyectos ni historias. |

El punto se actualiza solo cada 15 segundos.

![Indicador de la base de datos](capturas/31_led_base_datos.png)

---

## 13. Preguntas frecuentes y solución de problemas

| Situación | Causa probable | Qué hacer |
|---|---|---|
| El botón **Evaluar historia** no responde | La historia está vacía | Escriba el texto de la historia |
| *«Correo o contraseña incorrectos»* | Datos mal escritos | Revise mayúsculas y el dominio del correo |
| *«Demasiados intentos fallidos de inicio de sesión»* | Varios intentos fallidos seguidos | Espere unos minutos (hasta 15) |
| Aparece *«Acción no permitida»* | El texto parece aleatorio o un intento de manipulación | Reescriba el texto; si era legítimo, use **Creo que es un error** |
| *«Usuario pausado»* | Acumuló 5 bloqueos en 15 minutos | Espere 15 minutos o pida al docente revisar los reclamos |
| El asistente dice *modo de contingencia* | No hay proveedor de IA configurado | Es normal: funciona con reglas determinísticas |
| No veo el **Panel docente** | Su cuenta es de estudiante | Solo los docentes tienen acceso |
| El indicador de la barra superior está en rojo | La base de datos o el servidor no responden | Espere unos segundos; si continúa, avise al administrador |
| La sesión se cerró sola | El token expira a los 30 minutos | Vuelva a ingresar |
| No veo un proyecto como docente | Está asignado a otro docente | Pida la reasignación al administrador |

---

## 14. Glosario

| Término | Definición |
|---|---|
| **HU (Historia de Usuario)** | Descripción corta de una funcionalidad desde el punto de vista del usuario: *Como [rol] quiero [acción] para [beneficio]*. |
| **INVEST** | Independiente, Negociable, Valiosa, Estimable, Pequeña (*Small*) y Verificable (*Testable*). |
| **Criterio de aceptación** | Condición que debe cumplirse para dar la historia por terminada. |
| **Gherkin / BDD** | Formato *Dado que… Cuando… Entonces…* para escribir criterios verificables. |
| **Producto Backlog** | Lista ordenada de todo lo que se va a construir en un producto (término de Scrum). En HU-CHECK, cada proyecto es un Producto Backlog. |
| **Requerimiento** | Necesidad del producto que define el docente; funcional (RF, lo que el sistema hace) o no funcional (RNF, cómo debe comportarse). Se desglosa en historias de usuario. |
| **Épica** | Historia demasiado grande que debe dividirse en varias. |
| **Banda** | Categoría del puntaje: Aprobada, Requiere revisión o Rechazada. |
| **Rúbrica** | Conjunto de reglas, pesos y topes con que se califica cada historia (versión activa: 2.0.0). |
| **Similitud semántica** | Qué tanto se parecen dos textos en significado, no solo en palabras. |
| **Inyección de prompt** | Texto que intenta manipular las instrucciones de un sistema de IA. |
