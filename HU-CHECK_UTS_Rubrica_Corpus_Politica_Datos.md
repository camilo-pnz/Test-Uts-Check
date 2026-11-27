# HU-CHECK UTS — Informe Técnico: Rúbrica, Corpus de Validación y Política de Datos

**Proyecto de Grado:** Sistema Inteligente de Evaluación de Calidad de Historias de Usuario para Proyectos Académicos de Software  
**Institución:** Unidades Tecnológicas de Santander (UTS) — Tecnología en Desarrollo de Sistemas Informáticos / Ingeniería de Software  
**Periodo Académico:** 2026-2  
**Estado del Sistema:** Sprint 7 Completado (v0.7.0)

---

## 1. Rúbrica de Evaluación de Calidad (Versión 1.2.0)

La rúbrica de **HU-CHECK UTS** operacionaliza el estándar **INVEST** (*Independent, Negotiable, Valuable, Estimable, Small, Testable*) propuesto por Bill Wake, junto con la plantilla canónica de Connextra (*"Como [rol], quiero [acción], para [beneficio]"*) y la especificación BDD Gherkin (*"Dado que / Cuando / Entonces"*).

### 1.1 Estructura Ponderada de Dimensiones
La puntuación global del sistema varía de **0 a 100 puntos**, calculada como la suma ponderada lineal de 5 dimensiones ortogonales:

$$\text{Score Global} = \sum_{d \in D} \left( P_d \times \text{Score}_d \right)$$

Donde cada dimensión parte de una base de 100 puntos y deduce penalizaciones según los defectos detectados, garantizando no negatividad ($\text{Score}_d = \max(0, 100 - \sum \text{descuentos}_d)$):

| Dimensión | Peso ($P_d$) | Enfoque INVEST | Descripción Funcional |
| :--- | :---: | :---: | :--- |
| **Estructura Canónica** | **30%** | *Valuable* | Verifica la presencia y secuencia de la tríada Rol, Acción y Beneficio de negocio. |
| **Claridad y Precisión** | **25%** | *Negotiable / Testable* | Detecta términos subjetivos, imprecisos, pronombres ambiguos y dobles negaciones. |
| **Atomicidad** | **20%** | *Small / Independent* | Garantiza que la historia represente una sola unidad de entrega funcional y no múltiples requerimientos combinados. |
| **Estimabilidad** | **15%** | *Estimable* | Evalúa el contexto técnico mínimo (longitud y sustantivos de dominio) para dimensionar el esfuerzo. |
| **Criterios de Aceptación** | **10%** | *Testable (BDD)* | Evalúa la presencia y formalidad sintáctica de escenarios Gherkin comprobables. |
| **TOTAL** | **100%** | — | — |

---

### 1.2 Catálogo de Reglas y Deducciones de Puntaje
Cada hallazgo clasificado posee una severidad normalizada:
- **CRÍTICO:** Invalida la dimensión funcional (descuento del 100% en la dimensión respectiva).
- **MAYOR:** Defecto severo que reduce entre 30% y 60% el puntaje de la dimensión.
- **MENOR:** Desviación leve o recomendación estilística (descuento entre 15% y 25%).

```mermaid
graph TD
    HU[Historia de Usuario] --> NLP[Pipeline spaCy & Sintaxis]
    NLP --> E[Estructura - 30%]
    NLP --> C[Claridad - 25%]
    NLP --> A[Atomicidad - 20%]
    NLP --> EST[Estimabilidad - 15%]
    NLP --> CA[Criterios BDD - 10%]
    
    E --> |E001, E002, E003, E004| Dim1[Score Estructura]
    C --> |C001, C002, C003| Dim2[Score Claridad]
    A --> |A001, A002| Dim3[Score Atomicidad]
    EST --> |EST001, EST002| Dim4[Score Estimabilidad]
    CA --> |CA001..CA005| Dim5[Score Criterios]

    Dim1 & Dim2 & Dim3 & Dim4 & Dim5 --> SG[Score Global Ponderado: 0-100]
    SG --> B1[Aprobada: 80-100]
    SG --> B2[Requiere revisión: 60-79]
    SG --> B3[Rechazada: 0-59]
```

#### Detalle de Reglas por Dimensión:

| Código | Dimensión | Severidad | Descuento | Nombre y Criterio de Activación |
| :--- | :--- | :---: | :---: | :--- |
| **E001** | Estructura | CRÍTICO | -100% | **Falta el Rol**: No declara el actor (*"Como [rol]"*). |
| **E002** | Estructura | CRÍTICO | -100% | **Falta la Acción**: No declara la funcionalidad con verbo en infinitivo (*"quiero / necesito"*). |
| **E003** | Estructura | MAYOR | -50% | **Falta el Beneficio**: Omite el valor de negocio (*"para [beneficio]"*). |
| **E004** | Estructura | MENOR | -20% | **Orden Invertido**: Escribe primero el beneficio antes del rol (*"Para..., como... quiero..."*). |
| **C001** | Claridad | MAYOR | -30% c/u | **Términos Vagos**: Uso de adjetivos o adverbios no medibles (*"rápido", "fácil", "óptimo", "adecuado"*). |
| **C002** | Claridad | MENOR | -20% | **Pronombre Ambiguo**: Referencias sin sustantivo explícito (*"él", "ella", "esto", "aquello"*). |
| **C003** | Claridad | MAYOR | -40% | **Doble Negación**: Construcciones complejas como *"no permitir que no se guarde"*. |
| **A001** | Atomicidad | MAYOR | -60% | **Historia Compuesta**: Dos o más verbos de acción coordinados (*"quiero registrar... y descargar..."*). |
| **A002** | Atomicidad | MENOR | -25% | **Conector Sospechoso**: Presencia de conectores acumulativos (*"y además", "también", "así como"*). |
| **EST001** | Estimabilidad | MENOR | -30% | **Historia Demasiado Corta**: Menos de 10 palabras totales; falta contexto operacional. |
| **EST002** | Estimabilidad | MENOR | -20% | **Sin Sustantivos de Dominio**: No menciona entidades del software (*"tarea", "nota", "usuario"*). |
| **CA001** | Criterios BDD | MAYOR | -100% | **Sin Criterios de Aceptación**: No se configuraron criterios para comprobar la historia. |
| **CA002** | Criterios BDD | MAYOR | -40% | **Criterio sin Formato Gherkin**: Redactado en prosa informal sin la estructura *Dado/Cuando/Entonces*. |
| **CA003** | Criterios BDD | MAYOR | -35% | **Cláusula BDD Incompleta**: Falta la cláusula de resultado observable (*"Entonces"*). |
| **CA004** | Criterios BDD | MENOR | -25% | **Ambigüedad en Criterio**: Términos no comprobables dentro del escenario de prueba. |
| **CA005** | Criterios BDD | MENOR | -15% | **Sin Precondición**: Criterio omite el estado inicial (*"Dado que"*). |

### 1.3 Bandas de Clasificación de Calidad
- **Aprobada ($\ge 80.0$ pts) [✅]:** Cumple rigurosamente el formato Canónico, posee criterios BDD verificables, lenguaje preciso y atomicidad. Apta para estimación y desarrollo en sprint.
- **Requiere revisión ($60.0 - 79.9$ pts) [🔶]:** Funcionalidad entendible pero con oportunidades de mejora (términos vagos, falta de precondición BDD o beneficio impreciso).
- **Rechazada ($0.0 - 59.9$ pts) [❌]:** Defectos críticos en su formulación (ausencia de rol, sin acción definida, historia compuesta múltiple o ausencia total de criterios de comprobación).

---

## 2. Corpus Autorizado y Sintético para Validación

Para evaluar empíricamente la efectividad del motor algorítmico y preparar la validación piloto del **Sprint 8**, el proyecto estructura un corpus experimental estratificado en dos componentes:

### 2.1 Corpus Semilla / Piloto (`hu_piloto.json`)
Ubicado en `backend/app/nlp/corpus/hu_piloto.json`, comprende un conjunto de calibración inicial de casos reales y controlados:
1. **Control Positivo (Historias Correctas - INVEST 100 pts):** HUs completas del dominio académico (subida de tareas en PDF, consulta de historial académico, exportación CSV, gestión de rúbricas).
2. **Defectos Sintácticos Unitarios:** Casos diseñados para aislar la sensibilidad de cada regla:
   - Sin rol (`HU-SRO-001`, `HU-SRO-002`)
   - Sin beneficio (`HU-SBN-001`, `HU-SBN-002`, `HU-SBN-003`)
   - Orden invertido (`HU-ORD-001`)
3. **Defectos Semánticos y de Ambigüedad:** Casos con términos subjetivos de rendimiento o experiencia de usuario (`"rápido"`, `"amigable"`, `"eficiente"`).
4. **Defectos de Atomicidad:** HUs compuestas con conjunciones múltiples (`"subir y también ver..."`, `"y además..."`).
5. **Defectos Múltiples:** HUs informales típicas de estudiantes de primeros semestres que violan simultáneamente 3 o más reglas.

### 2.2 Estrategia de Expansión del Corpus Piloto (Sprint 8: 60 - 100 HUs)
Para la validación académica final de la memoria de grado, el corpus se consolida en una matriz de **60 a 100 HUs** mediante dos fuentes complementarias:

| Componente del Corpus | Cantidad | Fuente / Metodología | Propósito de Validación |
| :--- | :---: | :--- | :--- |
| **Corpus Real UTS** | 40 - 50 HUs | Backlogs de proyectos de grado y asignaturas de Ingeniería de Software de las UTS (2025 - 2026). | Evaluar la distribución real de errores cometidos por estudiantes y la utilidad práctica del sistema. |
| **Corpus Sintético de Control** | 30 - 50 HUs | Generación controlada balanceada cubriendo el 100% de combinaciones de la rúbrica v1.2.0. | Pruebas de estrés algorítmico, límites sintácticos y neutralización de inyección de prompts. |
| **Pares Semánticos (Duplicados)** | 20 pares | Parafraseo y reordenamiento intencional de requisitos funcionales. | Calibración de umbrales del modelo Sentence Transformers (≥ 0.88 duplicado exacto, ≥ 0.75 alta redundancia). |

### 2.3 Protocolo de Doble Ciego y Concordancia Inter-Evaluador
- **Ground Truth Docente:** Dos docentes evaluadores de las UTS valoran independientemente cada HU del corpus asignando puntaje numérico (0-100) y banda de calidad mediante el **Panel Docente (Sprint 6)**.
- **Métricas Estadísticas:**
  - **Concordancia Exacta de Banda (%):** Grado de acuerdo máquina-experto.
  - **Brecha Promedio de Puntuación (MAE / RMSE):** Diferencia absoluta promedio entre el puntaje algorítmico y el juicio humano.
  - **Coeficiente Kappa de Cohen ($\kappa$):** Determinación del grado de concordancia corrigiendo el efecto del azar.
  - **Matriz de Confusión:** Precisión, Exhaustividad (Recall) y F1-Score para la detección de cada regla individual.

---

## 3. Política de Tratamiento y Protección de Datos

En cumplimiento de la **Ley Estatutaria 1581 de 2012** (Régimen General de Protección de Datos Personales de Colombia), el **Decreto 1377 de 2013** y las directrices éticas de investigación de las Unidades Tecnológicas de Santander, HU-CHECK UTS implementa una política integral de gobernanza de datos.

```mermaid
graph LR
    User[Estudiante / Docente] -->|Autenticación JWT| RBAC[Control de Acceso RBAC]
    RBAC -->|Sanitización Anti-XSS| Sanitize[Limpieza de Entradas]
    Sanitize -->|Cifrado y Aislamiento| DB[(PostgreSQL hucheck_db)]
    DB --> Audit[Auditoría & Trazabilidad]
    DB --> Export[Exportación Documental Anonimizada]
```

### 3.1 Finalidad del Tratamiento
- **Fines Estrictamente Formativos y Académicos:** La recolección de historias de usuario, proyectos y evaluaciones tiene como único objetivo la retroalimentación pedagógica de estudiantes y docentes de las UTS y la validación científica de este Trabajo de Grado.
- **Sin Fines Comerciales:** Queda terminantemente prohibida la comercialización, cesión o explotación económica de los textos procesados.
- **Uso de Modelos de Inteligencia Artificial:** Las historias enviadas a través del módulo asistivo (Google Gemini / motor heurístico) se transmiten exclusivamente bajo sesiones efímeras sin almacenamiento persistente de terceros para entrenamiento público.

### 3.2 Periodo de Retención y Ciclo de Vida
- **Datos Activos:** Las historias de usuario y proyectos permanecen activos durante el semestre académico correspondiente a la asignatura o proyecto de grado.
- **Ciclo de Archivo:** Los usuarios y docentes pueden archivar proyectos (`status: ARCHIVADO`), restringiendo su edición pero preservando las métricas históricas de evaluación.
- **Derecho de Supresión (Cancelación):** A solicitud del estudiante o docente titular, sus historias y proyectos pueden ser eliminados definitivamente de la base de datos PostgreSQL, ejecutando el borrado en cascada de sus evaluaciones y revisiones asociadas.
- **Datos Estadísticos Agregados:** Las métricas de concordancia y resúmenes analíticos disociados de la identidad del autor se conservan por un periodo de hasta 2 años con fines de auditoría del proyecto de grado.

### 3.3 Control de Acceso Basado en Roles (RBAC)
El acceso a los datos se encuentra segmentado criptográficamente mediante tokens **JWT (JSON Web Tokens)** con firma HS256 y caducidad de 30 minutos:

| Rol | Alcance de Datos Permitido | Restricciones de Acceso |
| :--- | :--- | :--- |
| **`ESTUDIANTE`** | Acceso exclusivo a sus propios proyectos, historias y evaluaciones automáticas. | No puede visualizar proyectos de otros estudiantes ni emitir revisiones docentes. |
| **`DOCENTE`** | Visualización de proyectos y backlogs de estudiantes de su cohorte; emisión de valoraciones expertas (`expert_reviews`); descarga de actas CSV/XLSX. | No puede alterar el texto original de las historias de los estudiantes ni gestionar usuarios del sistema. |
| **`ADMIN`** | Supervisión técnica de la plataforma, auditoría OWASP y gestión de roles. | Auditoría técnica regulada. |

El aislamiento se ejecuta a nivel de consulta relacional mediante filtros forzados (`Project.owner_id == current_user.id`) en la capa de persistencia SQLAlchemy.

### 3.4 Anonimización, Privacidad y Blindaje Técnico (OWASP)
1. **Desidentificación de Datos Sensibles (PII):** Los estudiantes son instruidos a no incluir nombres de personas reales, números de documento, correos electrónicos personales ni secretos comerciales de empresas en las historias de usuario.
2. **Sanitización de Entradas (`sanitizer.py`):**
   - Eliminación de etiquetas HTML potencialmente maliciosas (`<script>`, `<iframe>`, `object`, `embed`).
   - Bloqueo de manejadores de eventos JavaScript (`onclick`, `onerror`).
   - Neutralización de caracteres de control nulos (`\x00`).
   - Limitación estricta de longitud (máximo 4,000 caracteres por historia) para mitigar vectores de denegación de servicio (DoS).
3. **Detección Preventiva de Prompt Injection (`detect_prompt_injection`):** Bloquea intentos de secuestro de contexto o manipulación de instrucciones hacia el motor de IA.
4. **Cifrado y Seguridad de Credenciales:**
   - Cifrado en tránsito forzado con protocolo HTTPS / TLS y cabecera HTTP `Strict-Transport-Security` (HSTS).
   - Hashing seguro de contraseñas de usuarios mediante algoritmos criptográficos robustos con sal (bcrypt / Argon2).
   - Rate Limiting de 120 peticiones/minuto por IP para prevenir ataques de fuerza bruta o raspado de datos (scraping).

---

## 4. Conclusiones y Viabilidad Académica

1. **Rúbrica Madura:** La rúbrica v1.2.0 con 5 dimensiones y 16 reglas sintáctico-semánticas cubre de forma integral el marco INVEST, proporcionando retroalimentación explicable a nivel de línea y deducción matemática predecible.
2. **Corpus Balanceado:** La estratificación del corpus entre historias reales de las UTS y casos sintéticos controlados asegura un banco de pruebas adecuado para la validación del Sprint 8 (60-100 HUs) y la posterior sustentación de grado.
3. **Gobernanza de Datos Conforme a la Ley:** La política de datos cumple a cabalidad con la Ley 1581 de 2012 colombiana, protegiendo los derechos de autor de los estudiantes, restringiendo el acceso por roles RBAC y blindando la plataforma con estándares de ciberseguridad OWASP Top 10.
