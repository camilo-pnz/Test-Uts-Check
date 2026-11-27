# Banco de Pruebas: Evaluación de Historias de Usuario (HU-CHECK UTS)

Este documento contiene un conjunto de **10 Historias de Usuario (HUs)** diseñadas para evaluar y validar el motor de análisis de calidad de **HU-CHECK UTS**. Cubre casos de éxito, errores comunes de redacción, términos ambiguos, historias compuestas y criterios de aceptación BDD (Gherkin).

---

## Tabla Resumen de Casos de Prueba

| ID | Título | Tipo de Caso | Banda Esperada | Regla / Dimensión Principal |
|---|---|---|:---:|---|
| **HU-01** | Consulta de calificaciones por corte | Excelente (BDD completo) | ✅ Aprobada (80-100) | Estructura + BDD Gherkin |
| **HU-02** | Registro de asistencia a tutorías | Excelente (Sin ambigüedad) | ✅ Aprobada (80-100) | Estructura + ROL específico |
| **HU-03** | Descarga de horario en PDF | Defecto: Falta ROL | ❌ Rechazada / 🔶 Revisión | `E001` (Falta ROL) |
| **HU-04** | Bloqueo de cuentas inactivas | Defecto: Falta BENEFICIO | 🔶 Requiere revisión | `E003` (Falta BENEFICIO) |
| **HU-05** | Alerta de entrega de informe | Defecto: Falta ACCIÓN modal | ❌ Rechazada | `E002` (Falta ACCIÓN / Redacción pasiva) |
| **HU-06** | Interfaz amigable y rápida | Defecto: Términos vagos | 🔶 Revisión / ❌ Rechazada | Dimensión Claridad (Términos vagos) |
| **HU-07** | Envío de informes de práctica | Defecto: Pronombres ambiguos | 🔶 Requiere revisión | Pronombres de 3ra persona sin referente |
| **HU-08** | Calificación masiva y reportes | Defecto: HU no atómica (Compuesta) | 🔶 Requiere revisión | Dimensión Atomicidad (Conectores `y también`) |
| **HU-09** | Solicitud de prórroga | Defecto: Criterios no Gherkin | 🔶 Requiere revisión | `CA002` (Criterios sin formato BDD) |
| **HU-10** | Recuperación de contraseña | Defecto: BDD sin precondición | 🔶 Requiere revisión | `CA005` (Falta cláusula `Dado`) |

---

## Detalle de las Historias de Usuario

### 1. HU-01: Consulta de calificaciones por corte
* **Objetivo:** Validar la puntuación máxima con estructura completa y criterios de aceptación BDD.
* **Texto de la HU:**
  ```text
  Como estudiante matriculado, quiero consultar las calificaciones del corte actual en el portal académico, para conocer mi rendimiento académico antes del cierre del periodo.
  ```
* **Criterios de aceptación:**
  ```gherkin
  Dado que el estudiante ha iniciado sesión y se encuentra en el periodo lectivo activo,
  Cuando accede a la sección de «Calificaciones»,
  Entonces el sistema muestra la lista de asignaturas con sus notas parciales del corte y el promedio ponderado calculado.
  ```
* **Resultado esperado:** ✅ **Aprobada (Banda 80-100)**. Cumple con la tríada ROL + ACCIÓN + BENEFICIO y el formato Gherkin estándar.

---

### 2. HU-02: Registro de asistencia a tutorías
* **Objetivo:** Validar rol institucional específico y redacción orientada a valor de usuario.
* **Texto de la HU:**
  ```text
  Como docente consejero, necesito registrar la asistencia de los estudiantes a las sesiones de tutoría, para realizar el seguimiento al plan de acompañamiento estudiantil.
  ```
* **Criterios de aceptación:**
  ```gherkin
  Dado que el docente tiene una sesión de tutoría programada para el día actual,
  Cuando marca como «Asistió» a un estudiante de la lista,
  Entonces el sistema guarda el registro con fecha y hora y actualiza el porcentaje de asistencia del alumno.
  ```
* **Resultado esperado:** ✅ **Aprobada (Banda 80-100)**. Verbo modal adecuado (`necesito`) y criterios BDD completos.

---

### 3. HU-03: Descarga de horario en PDF (Falta de ROL)
* **Objetivo:** Verificar la activación de la regla crítica `E001` ante la ausencia del actor.
* **Texto de la HU:**
  ```text
  Quiero descargar el horario de clases en formato PDF, para tenerlo disponible sin conexión a internet.
  ```
* **Criterios de aceptación:** *(Opcional / Vacío)*
* **Resultado esperado:** ❌ **Rechazada** o 🔶 **Requiere revisión**.
* **Fallo detectado:** Regla **`E001` (Falta el ROL)**. El motor debe sugerir: *«Inicia la HU con "Como [rol]" para identificar al actor.»*

---

### 4. HU-04: Bloqueo de cuentas inactivas (Falta de BENEFICIO)
* **Objetivo:** Verificar la activación de la regla mayor `E003` cuando no se justifica el valor.
* **Texto de la HU:**
  ```text
  Como administrador del sistema, quiero bloquear temporalmente las cuentas de usuarios con más de 90 días de inactividad.
  ```
* **Criterios de aceptación:**
  ```gherkin
  Dado que una cuenta lleva más de 90 días sin iniciar sesión,
  Cuando se ejecuta el proceso nocturno de mantenimiento,
  Entonces el estado de la cuenta cambia a «Inactiva».
  ```
* **Resultado esperado:** 🔶 **Requiere revisión**.
* **Fallo detectado:** Regla **`E003` (Falta el BENEFICIO)**. El motor debe sugerir agregar la cláusula *«para [beneficio]»*.

---

### 5. HU-05: Alerta de entrega de informe (Falta de ACCIÓN modal)
* **Objetivo:** Verificar la penalización de redacción en lenguaje de sistema o sin verbo modal explícito.
* **Texto de la HU:**
  ```text
  Como estudiante de trabajo social, el sistema debe mostrar una alerta en rojo cuando falten 3 días para la entrega final del informe.
  ```
* **Resultado esperado:** ❌ **Rechazada**.
* **Fallo detectado:** Regla **`E002` (Falta la ACCIÓN)**. La redacción no expresa la intención con verbos modales (`quiero`, `necesito`, `deseo`).

---

### 6. HU-06: Interfaz amigable y rápida (Términos vagos y subjetivos)
* **Objetivo:** Poner a prueba el catálogo de términos vagos de la rúbrica de NLP.
* **Texto de la HU:**
  ```text
  Como usuario del sistema, quiero una interfaz súper intuitiva y amigable que cargue muy rápido y sea fácil de usar, para sentirme cómodo navegando.
  ```
* **Resultado esperado:** ❌ **Rechazada** o 🔶 **Alta penalización en la dimensión Claridad**.
* **Fallo detectado:** Detección de términos no medibles del catálogo: `rápido`, `fácil`, `intuitivo`, `amigable`, `cómodo`. El motor debe sugerir métricas cuantificables (ej. tiempos de respuesta en segundos).

---

### 7. HU-07: Envío de informes de práctica (Pronombres ambiguos)
* **Objetivo:** Evaluar la detección de pronombres de tercera persona sin referente explícito.
* **Texto de la HU:**
  ```text
  Como coordinador de carrera, quiero enviar el informe de práctica a los asesores para que ellos lo revisen con ellos mismos según lo acordado en aquello.
  ```
* **Resultado esperado:** 🔶 **Requiere revisión**.
* **Fallo detectado:** Alerta por pronombres ambiguos: `ellos`, `aquello`. El sistema solicita especificar las identidades exactas.

---

### 8. HU-08: Calificación masiva y reportes (Historia No Atómica / Compuesta)
* **Objetivo:** Probar la detección de historias no atómicas o épicas mediante conectores de composición.
* **Texto de la HU:**
  ```text
  Como docente, quiero calificar las entregas de los estudiantes y también exportar las notas a Excel, además de enviar un correo masivo con la retroalimentación y al mismo tiempo publicar el cuadro de honor.
  ```
* **Resultado esperado:** 🔶 **Requiere revisión / Alerta de Atomicidad**.
* **Fallo detectado:** Conectores de composición detectados: `y también`, `además de`, `al mismo tiempo`. El sistema sugiere dividir la historia en tareas individuales e independientes (criterio `I` de INVEST).

---

### 9. HU-09: Solicitud de prórroga (Criterios no Gherkin)
* **Objetivo:** Probar el evaluador de criterios de aceptación cuando se usan viñetas informales.
* **Texto de la HU:**
  ```text
  Como estudiante, quiero solicitar prórroga de entrega de actividades, para justificar mi retraso por fuerza mayor.
  ```
* **Criterios de aceptación:**
  ```text
  - El estudiante debe adjuntar el soporte médico o laboral.
  - El profesor tiene que ver el botón para aceptar o rechazar.
  - Que le llegue una notificación por correo al alumno.
  ```
* **Resultado esperado:** 🔶 **Requiere revisión**.
* **Fallo detectado:** Regla **`CA002` (Formato no Gherkin)**. El evaluador debe sugerir reformular los criterios con la estructura `Dado [contexto] Cuando [evento] Entonces [resultado]`.

---

### 10. HU-10: Recuperación de contraseña (BDD sin precondición)
* **Objetivo:** Evaluar la completitud de la cláusula BDD (falta el contexto inicial).
* **Texto de la HU:**
  ```text
  Como estudiante, quiero recuperar mi contraseña mediante correo institucional, para acceder a mi cuenta si la he olvidado.
  ```
* **Criterios de aceptación:**
  ```gherkin
  Cuando ingreso mi correo institucional y presiono «Restablecer»,
  Entonces recibo un enlace temporal con validez de 15 minutos en mi bandeja de entrada.
  ```
* **Resultado esperado:** 🔶 **Requiere revisión**.
* **Fallo detectado:** Regla **`CA005` (Falta precondición)** o **`CA003` (Cláusula incompleta)**. Falta la cláusula `Dado [precondición]` (ejemplo: *Dado que el estudiante tiene una cuenta activa...*).

---

## Instrucciones para probar en la aplicación

1. Abre el navegador en: **[http://localhost:5173](http://localhost:5173)**.
2. Ingresa al módulo de **Evaluación de Historias de Usuario**.
3. Copia el **Texto de la HU** y los **Criterios de aceptación** correspondientes a cada caso.
4. Presiona **Evaluar** y compara el resultado con la columna **Resultado esperado** de este documento.
