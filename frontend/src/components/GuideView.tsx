import React from 'react'
import { ALCANCE_HACE, ALCANCE_NO_HACE } from '../alcance'
import {
  Layers,
  Sparkles,
  Award,
  ListChecks,
  GitCompare,
  Cpu,
  Network,
  GraduationCap,
  FileSpreadsheet,
  TrendingUp,
  ShieldCheck,
  Bot,
  Eye,
  BookOpen,
  Target,
} from 'lucide-react'

export const GuideView: React.FC = () => {
  const dimensions = [
    {
      name: 'Estructura Canónica',
      weight: '13%',
      desc: 'Verifica la presencia completa del triplete de Connextra: Rol ("Como..."), Acción ("quiero...") y Beneficio de negocio ("para..."), su orden canónico y que el valor sea para el rol. Criterio INVEST: V.',
      icon: <Layers className="w-5 h-5 text-uts-verde-escudo" />,
      rules: ['E001: Falta rol (CRÍTICO)', 'E002: Falta acción (CRÍTICO)', 'E003: Falta beneficio (MAYOR)', 'E004: Orden incorrecto (MENOR)', 'E005: Rol genérico (MAYOR)', 'E006: Rol técnico (MAYOR)', 'E007: Beneficio vacío (MAYOR)', 'E008: Plantilla sin diligenciar (CRÍTICO)', 'E010: Varios roles (MAYOR)', 'E011: Tarea demasiado pequeña (MAYOR)', 'E012: Beneficio para el equipo de desarrollo (MAYOR)'],
    },
    {
      name: 'Claridad y Precisión',
      weight: '32%',
      desc: 'Detecta palabras vagas ("fácil", "rápido", "que no se caiga"), referencias sin referente, negaciones enredadas, verbos comodín e imposición de tecnología, interfaz o plazos. Criterios INVEST: C (clara), T y N.',
      icon: <Sparkles className="w-5 h-5 text-uts-verde-escudo" />,
      rules: ['C001: Término vago (MAYOR)', 'C007: Varios términos vagos (CRÍTICO)', 'C002: Referencia sin referente (MENOR)', 'C003: Negación enredada (MAYOR)', 'C004: Imposición de tecnología (MAYOR)', 'C008: Condiciones encadenadas (MAYOR)', 'C010: Verbo comodín (MAYOR)', 'C011: Siglas o jerga (MAYOR)', 'C012: Dicta la interfaz (MAYOR)', 'C013: Fija plazo o responsable (MAYOR)', 'C014: Plantilla sin diligenciar (CRÍTICO)'],
    },
    {
      name: 'Criterios de Aceptación',
      weight: '24%',
      desc: 'Evalúa la existencia y formato de escenarios comprobables usando la sintaxis BDD Dado [contexto], Cuando [evento], Entonces [resultado], con datos concretos y resultados observables. Criterios INVEST: G (Gherkin) y T.',
      icon: <ListChecks className="w-5 h-5 text-uts-verde-escudo" />,
      rules: ['CA001: Sin criterios de aceptación (CRÍTICO)', 'CA002: Criterio sin formato BDD (CRÍTICO)', 'CA003: Falta cláusula Entonces (MAYOR)', 'CA004: Resultado ambiguo o no observable (MAYOR)', 'CA005: Falta precondición Dado que (MENOR)', 'CA006: Mezcla de idiomas (MAYOR)', 'CA007: Varios Cuando (MAYOR)', 'CA009: Sin datos concretos (MAYOR)', 'CA011: Lista comprobable sin Gherkin (MAYOR)', 'CA014: La HU pide algo no comprobable (CRÍTICO)'],
    },
    {
      name: 'Atomicidad',
      weight: '14%',
      desc: 'Determina si la historia busca cumplir un único objetivo funcional en lugar de agrupar múltiples funcionalidades, roles, beneficios o un flujo completo ("desde que... hasta que..."). Criterio INVEST: S.',
      icon: <Sparkles className="w-5 h-5 text-uts-verde-escudo" />,
      rules: ['A001: Historia compuesta (CRÍTICO)', 'A002: Conector o posdata (MENOR)', 'A004: Dos acciones separables (MAYOR)', 'A005: Épica en una frase corta (CRÍTICO)', 'A006: Flujo de extremo a extremo (CRÍTICO)', 'A007: Varios roles (MAYOR)', 'A008: Varios beneficios (MAYOR)', 'A009: Funcional y no funcional mezclados (MAYOR)'],
    },
    {
      name: 'Estimabilidad',
      weight: '17%',
      desc: 'Analiza si el equipo puede dimensionar el esfuerzo: alcance acotado, sin dependencias de otras historias o de terceros y sin técnicas por investigar. Criterios INVEST: E e I.',
      icon: <Award className="w-5 h-5 text-uts-verde-escudo" />,
      rules: ['EST001: Brevedad excesiva (MENOR)', 'EST003: Alcance masivo (CRÍTICO)', 'EST004: Depende de otra historia (CRÍTICO)', 'EST005: Sin criterios de aceptación (MAYOR)', 'EST006: Términos subjetivos (MAYOR)', 'EST007: Depende de un tercero (MAYOR)', 'EST008: Alcance sin límites (MAYOR)', 'EST009: Requiere investigación (MAYOR)'],
    },
  ]

  const investItems = [
    { letter: 'I', name: 'Independent', desc: 'La historia debe ser autónoma. No debe solaparse semánticamente ni depender fuertemente de otras para ser implementada.', dimension: 'Similitud Semántica' },
    { letter: 'N', name: 'Negotiable', desc: 'No es un contrato cerrado; es una invitación a la conversación entre el equipo y los stakeholders.', dimension: 'Claridad y Precisión' },
    { letter: 'V', name: 'Valuable', desc: 'Debe entregar valor tangible para el usuario final o negocio, explicitado claramente en la cláusula Para [beneficio].', dimension: 'Estructura Canónica' },
    { letter: 'E', name: 'Estimable', desc: 'El alcance debe ser comprensible y sin ambigüedades excesivas para que los desarrolladores puedan estimar el esfuerzo.', dimension: 'Estimabilidad' },
    { letter: 'S', name: 'Small', desc: 'Debe ser lo suficientemente pequeña para completarse dentro de un único Sprint, evitando historias compuestas.', dimension: 'Atomicidad' },
    { letter: 'T', name: 'Testable', desc: 'Debe contar con criterios de aceptación comprobables y escenarios Gherkin BDD que permitan verificar su cumplimiento.', dimension: 'Criterios de Aceptación' },
  ]

  return (
    <div className="max-w-6xl mx-auto px-4 py-8 space-y-8 animate-fade-in">
      {/* Encabezado Principal */}
      <div className="text-center max-w-2xl mx-auto">
        <span className="badge bg-oliva-fondo text-oliva border border-oliva text-xs font-heading font-semibold mb-3">
          <BookOpen className="w-3.5 h-3.5 text-enlace" /> Metodología de Calidad UTS · Sprint 8
        </span>
        <h1 className="text-3xl sm:text-4xl font-heading font-extrabold text-uts-verde-oscuro tracking-tight mb-2">
          Rúbrica de Calidad e INVEST
        </h1>
        <p className="text-sm text-uts-gris leading-relaxed">
          Guía metodológica sobre criterios, analítica académica, valoración experta y similitud semántica en HU-CHECK UTS.
        </p>
      </div>

      {/* Alcance declarado (Sprint 8, corrección C-01 del Scrum Master) */}
      <div id="alcance" className="card scroll-mt-24 p-6 bg-uts-blanco border-uts-arena shadow-uts-card">
        <h3 className="text-base font-heading font-bold text-uts-verde-oscuro mb-2 flex items-center gap-2">
          <Target className="w-5 h-5 text-uts-verde-escudo" />
          <span>Alcance de HU-CHECK UTS</span>
        </h3>
        <p className="text-xs text-uts-gris leading-relaxed mb-4">
          HU-CHECK UTS es una herramienta para construir y evaluar historias de usuario en
          proyectos académicos. Este es su alcance: lo que no aparece aquí no forma parte del
          producto.
        </p>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div className="p-4 rounded-xl bg-oliva-fondo border border-oliva">
            <h4 className="font-heading font-bold text-oliva text-sm mb-2">Dentro del alcance</h4>
            <ul className="list-disc pl-5 space-y-1 text-xs text-uts-gris leading-relaxed">
              {ALCANCE_HACE.map((t) => (
                <li key={t}>{t}</li>
              ))}
            </ul>
          </div>
          <div className="p-4 rounded-xl bg-arcilla-fondo border border-arcilla">
            <h4 className="font-heading font-bold text-arcilla text-sm mb-2">Fuera del alcance</h4>
            <ul className="list-disc pl-5 space-y-1 text-xs text-uts-gris leading-relaxed">
              {ALCANCE_NO_HACE.map((t) => (
                <li key={t}>{t}</li>
              ))}
            </ul>
          </div>
        </div>
      </div>

      {/* Bandas de Calidad */}
      <div className="card p-6 bg-uts-blanco border-uts-arena shadow-uts-card">
        <h3 className="text-base font-heading font-bold text-uts-verde-oscuro mb-4 flex items-center gap-2">
          <Award className="w-5 h-5 text-uts-verde-escudo" />
          <span>Bandas de Calidad de HU-CHECK</span>
        </h3>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          <div className="p-4 rounded-xl bg-oliva-fondo border border-oliva space-y-2">
            <div className="flex items-center gap-2">
              <span className="text-xl">✅</span>
              <h4 className="font-heading font-bold text-oliva text-sm">Aprobada (≥ 80 pts)</h4>
            </div>
            <p className="text-xs text-[#D4E8D7] leading-relaxed">
              Cumple con los estándares INVEST. Tiene estructura canónica impecable, sin ambigüedades
              y con criterios de aceptación comprobables. Lista para ingresar al Sprint Backlog.
            </p>
          </div>

          <div className="p-4 rounded-xl bg-ocre-fondo border border-ocre space-y-2">
            <div className="flex items-center gap-2">
              <span className="text-xl">🔶</span>
              <h4 className="font-heading font-bold text-ocre text-sm">Requiere Revisión (60 - 79 pts)</h4>
            </div>
            <p className="text-xs text-[#E8DCCF] leading-relaxed">
              La historia tiene intención clara pero presenta hallazgos de severidad media (p. ej.
              palabras subjetivas como "fácil" o criterios de aceptación incompletos). Requiere ajustes.
            </p>
          </div>

          <div className="p-4 rounded-xl bg-arcilla-fondo border border-arcilla space-y-2">
            <div className="flex items-center gap-2">
              <span className="text-xl">❌</span>
              <h4 className="font-heading font-bold text-arcilla text-sm">Rechazada (&lt; 60 pts)</h4>
            </div>
            <p className="text-xs text-[#E8D4D4] leading-relaxed">
              Carece de elementos estructurales básicos (rol, acción o beneficio) o presenta
              múltiples fallos críticos de ambigüedad. No es apta para ser desarrollada sin reescritura.
            </p>
          </div>
        </div>
      </div>

      {/* Las 5 Dimensiones */}
      <div className="space-y-4">
        <h3 className="text-base font-heading font-bold text-uts-verde-oscuro flex items-center gap-2">
          <Layers className="w-5 h-5 text-uts-verde-escudo" />
          <span>Las 5 Dimensiones Evaluadas y sus Ponderaciones</span>
        </h3>
        <p className="text-xs text-uts-gris leading-relaxed">
          Rúbrica v2.0.0, recalibrada con el Gold Standard v2. Cada regla pone un tope (de 0 a 2) a uno o
          más criterios INVEST de su dimensión; el nivel del criterio es el tope más bajo y la dimensión
          es el promedio de sus criterios en escala 0-100. Por eso dos hallazgos sobre el mismo criterio
          no se suman: cuenta el más severo.
        </p>
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {dimensions.map((dim) => (
            <div key={dim.name} className="card p-5 bg-uts-blanco border-uts-arena space-y-3 shadow-sm hover:border-uts-borde/50 transition-all">
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2">
                  <div className="p-2 rounded-lg bg-uts-papel border border-uts-arena">{dim.icon}</div>
                  <h4 className="font-heading font-bold text-uts-verde-oscuro text-sm">{dim.name}</h4>
                </div>
                <span className="badge bg-accion text-sobre-accion text-xs font-bold font-heading">
                  {dim.weight}
                </span>
              </div>
              <p className="text-xs text-uts-gris leading-relaxed">{dim.desc}</p>
              <div className="pt-2 border-t border-uts-arena">
                <span className="uts-cejilla text-uts-apagado block mb-1">
                  Reglas asociadas:
                </span>
                <div className="flex flex-wrap gap-1">
                  {dim.rules.map((r) => (
                    <span
                      key={r}
                      className="text-[10px] px-2 py-0.5 rounded bg-uts-papel border border-uts-arena text-uts-tinta font-mono font-medium"
                    >
                      {r}
                    </span>
                  ))}
                </div>
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Guía BDD Gherkin (Sprint 4) */}
      <div className="card p-6 bg-uts-blanco border-uts-arena shadow-sm space-y-4">
        <div className="flex items-center gap-2">
          <ListChecks className="w-5 h-5 text-uts-verde-escudo" />
          <h3 className="text-base font-heading font-bold text-uts-verde-oscuro">
            Estándar Gherkin BDD en Criterios de Aceptación
          </h3>
        </div>
        <p className="text-xs text-uts-gris leading-relaxed">
          Los criterios de aceptación definen los límites funcionales y permiten verificar que la historia
          fue implementada correctamente. HU-CHECK UTS valida que cada criterio cumpla con la estructura
          Behavior-Driven Development (BDD):
        </p>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
          <div className="p-4 rounded-xl bg-uts-papel border border-uts-arena space-y-1">
            <span className="badge bg-accion text-sobre-accion text-[10px] font-heading font-bold">
              1. PRECONDICIÓN
            </span>
            <h4 className="text-xs font-heading font-bold text-uts-verde-oscuro">DADO / DADO QUE</h4>
            <p className="text-[11px] text-uts-gris leading-relaxed">
              Describe el estado o contexto inicial del sistema antes de que ocurra la interacción.
            </p>
            <div className="text-[10px] font-mono text-uts-verde-escudo font-semibold pt-1">
              "Dado que he iniciado sesión..."
            </div>
          </div>

          <div className="p-4 rounded-xl bg-uts-papel border border-uts-arena space-y-1">
            <span className="badge bg-[#581C87] text-white text-[10px] font-heading font-bold">
              2. EVENTO O ACCIÓN
            </span>
            <h4 className="text-xs font-heading font-bold text-uts-verde-oscuro">CUANDO</h4>
            <p className="text-[11px] text-uts-gris leading-relaxed">
              Especifica el evento, acción o estímulo desencadenado por el usuario o un servicio externo.
            </p>
            <div className="text-[10px] font-mono text-[#581C87] dark:text-[#E2C9FF] font-semibold pt-1">
              "cuando presiono el botón guardar..."
            </div>
          </div>

          <div className="p-4 rounded-xl bg-uts-papel border border-uts-arena space-y-1">
            <span className="badge bg-oliva-fondo text-oliva border border-oliva text-[10px] font-heading font-bold">
              3. RESULTADO ESPERADO
            </span>
            <h4 className="text-xs font-heading font-bold text-uts-verde-oscuro">ENTONCES</h4>
            <p className="text-[11px] text-uts-gris leading-relaxed">
              Indica la consecuencia observable, verificable y comprobable que el sistema debe producir.
            </p>
            <div className="text-[10px] font-mono text-oliva font-semibold pt-1">
              "entonces se confirma el registro."
            </div>
          </div>
        </div>
      </div>

      {/* Similitud Semántica & Duplicados (Sprint 5) */}
      <div className="card p-6 bg-uts-blanco border-uts-arena shadow-sm space-y-5">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            <GitCompare className="w-5 h-5 text-[#581C87]" />
            <h3 className="text-base font-heading font-bold text-uts-verde-oscuro">
              Similitud Semántica, Redundancia y Detección de Duplicados
            </h3>
          </div>
          <span className="badge bg-[#581C87] text-white text-xs font-heading font-semibold">
            Sprint 5
          </span>
        </div>

        <p className="text-xs text-uts-gris leading-relaxed">
          Para garantizar el principio <strong className="text-uts-verde-oscuro">Independent (I)</strong> de INVEST,
          HU-CHECK UTS integra un motor de procesamiento de lenguaje natural impulsado por modelos
          de <strong className="text-[#581C87]">Sentence Transformers multilingües</strong> (
          <code className="text-uts-verde-escudo font-mono text-[11px] bg-uts-arena px-1.5 py-0.5 rounded">paraphrase-multilingual-MiniLM-L12-v2</code>).
          Este modelo calcula la similitud coseno entre representaciones vectoriales densas, detectando
          duplicados y solapamientos funcionales incluso cuando se utilizan palabras o estructuras sintácticas distintas.
        </p>

        {/* 4 Umbrales Calibrados */}
        <div>
          <h4 className="uts-cejilla text-uts-gris mb-3 flex items-center gap-2">
            <Cpu className="w-4 h-4 text-uts-borde" />
            <span>Escala de Calibración de Similitud Coseno</span>
          </h4>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-3">
            <div className="p-3.5 rounded-xl bg-arcilla-fondo border border-arcilla space-y-1.5">
              <div className="flex items-center justify-between">
                <span className="badge badge-critical text-[10px]">
                  ≥ 88%
                </span>
                <span className="text-arcilla text-xs font-heading font-bold">DUPLICADO EXACTO</span>
              </div>
              <p className="text-[11px] text-[#E8D4D4] leading-relaxed">
                Paráfrasis casi idéntica o misma necesidad con formulación alternativa.
              </p>
              <div className="text-[10px] text-arcilla font-semibold pt-1">
                ⚠️ Acción: Eliminar o conservar una sola historia.
              </div>
            </div>

            <div className="p-3.5 rounded-xl bg-ocre-fondo border border-ocre space-y-1.5">
              <div className="flex items-center justify-between">
                <span className="badge badge-mayor text-[10px]">
                  75% - 87%
                </span>
                <span className="text-ocre text-xs font-heading font-bold">ALTA REDUNDANCIA</span>
              </div>
              <p className="text-[11px] text-[#E8DCCF] leading-relaxed">
                Fuerte solapamiento funcional entre historias del backlog.
              </p>
              <div className="text-[10px] text-ocre font-semibold pt-1">
                💡 Acción: Fusionar historias o delimitar alcances.
              </div>
            </div>

            <div className="p-3.5 rounded-xl bg-hueco border border-[#581C87] space-y-1.5">
              <div className="flex items-center justify-between">
                <span className="badge badge-menor text-[10px]">
                  55% - 74%
                </span>
                <span className="text-tinta text-xs font-heading font-bold">SIMILITUD MODERADA</span>
              </div>
              <p className="text-[11px] text-tinta leading-relaxed">
                Historias afines del mismo dominio con objetivos o criterios complementarios.
              </p>
              <div className="text-[10px] text-tinta font-semibold pt-1">
                ✓ Acción: Coexistencia válida, verificar criterios.
              </div>
            </div>

            <div className="p-3.5 rounded-xl bg-oliva-fondo border border-oliva space-y-1.5">
              <div className="flex items-center justify-between">
                <span className="badge badge-approved text-[10px]">
                  &lt; 55%
                </span>
                <span className="text-oliva text-xs font-heading font-bold">INDEPENDIENTE</span>
              </div>
              <p className="text-[11px] text-[#D4E8D7] leading-relaxed">
                Sin solapamiento semántico relevante en el backlog.
              </p>
              <div className="text-[10px] text-oliva font-semibold pt-1">
                ✓ Principio INVEST Independent plenamente satisfecho.
              </div>
            </div>
          </div>
        </div>

        {/* Matriz y Redundancia del Backlog */}
        <div className="p-4 rounded-xl bg-uts-papel border border-uts-arena space-y-2">
          <div className="flex items-center gap-2">
            <Network className="w-4 h-4 text-uts-verde-escudo" />
            <h4 className="text-xs font-heading font-bold text-uts-verde-oscuro">Matriz NxN e Índice de Redundancia del Backlog</h4>
          </div>
          <p className="text-xs text-uts-gris leading-relaxed">
            En el Producto Backlog, HU-CHECK genera una <strong className="text-uts-verde-oscuro">Matriz de Similitud NxN</strong> que
            compara todas las historias entre sí y calcula el <strong className="text-uts-verde-escudo">Índice de Redundancia Global</strong>:
            porcentaje de pares únicos con similitud ≥ 75%.
          </p>
          <div className="flex flex-wrap gap-3 pt-1 text-[11px]">
            <span className="text-[#2b4519] dark:text-oliva font-bold">● &lt; 10%: Backlog Saludable</span>
            <span className="text-[#6d4c1b] dark:text-ocre font-bold">● 10% - 24%: Redundancia Moderada</span>
            <span className="text-[#6D100A] dark:text-arcilla font-bold">● ≥ 25%: Alto Riesgo de Duplicidad</span>
          </div>
        </div>
      </div>

      {/* Principios INVEST */}
      <div className="card p-6 bg-uts-blanco border-uts-arena shadow-sm">
        <h3 className="text-base font-heading font-bold text-uts-verde-oscuro mb-4 flex items-center gap-2">
          <Sparkles className="w-5 h-5 text-uts-verde-escudo" />
          <span>El Acrónimo INVEST (Bill Wake)</span>
        </h3>
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3">
          {investItems.map((inv) => (
            <div
              key={inv.letter}
              className="p-4 rounded-xl bg-uts-papel border border-uts-arena hover:border-uts-borde/50 transition-all flex items-start gap-3"
            >
              <div className="w-8 h-8 rounded-lg bg-accion flex items-center justify-center font-heading font-extrabold text-enlace text-base shrink-0 shadow-sm">
                {inv.letter}
              </div>
              <div>
                <h4 className="text-xs font-heading font-bold text-uts-verde-oscuro mb-0.5">{inv.name}</h4>
                <p className="text-[11px] text-uts-gris leading-relaxed mb-1.5">{inv.desc}</p>
                <span className="text-[10px] text-uts-verde-escudo font-bold">
                  → {inv.dimension}
                </span>
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Panel Docente, Métricas & Exportación (Sprint 6) */}
      <div className="card p-6 bg-uts-blanco border-uts-arena shadow-sm space-y-5">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            <GraduationCap className="w-5 h-5 text-uts-verde-escudo" />
            <h3 className="text-base font-heading font-bold text-uts-verde-oscuro">
              Panel Docente, Métricas de Cohorte & Valoración Experta
            </h3>
          </div>
          <span className="badge bg-accion text-sobre-accion text-xs font-heading font-semibold">
            Sprint 6
          </span>
        </div>

        <p className="text-xs text-uts-gris leading-relaxed">
          El Sprint 6 de HU-CHECK UTS introduce herramientas de analítica académica y supervisión docente para
          evaluadores y profesores de proyectos de software en las Unidades Tecnológicas de Santander (UTS).
        </p>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          <div className="p-4 rounded-xl bg-uts-papel border border-uts-arena space-y-2">
            <div className="flex items-center gap-2">
              <Award className="w-4 h-4 text-uts-verde-escudo" />
              <h4 className="text-xs font-heading font-bold text-uts-verde-oscuro">Valoración Experta Humana</h4>
            </div>
            <p className="text-[11px] text-uts-gris leading-relaxed">
              Permite al docente contrastar el dictamen automático de la máquina con su propio criterio profesional,
              asignando puntajes numéricos (0-100), bandas de calidad y retroalimentación pedagógica cualitativa.
            </p>
          </div>

          <div className="p-4 rounded-xl bg-uts-papel border border-uts-arena space-y-2">
            <div className="flex items-center gap-2">
              <TrendingUp className="w-4 h-4 text-uts-verde-escudo" />
              <h4 className="text-xs font-heading font-bold text-uts-verde-oscuro">Brecha de Concordancia</h4>
            </div>
            <p className="text-[11px] text-uts-gris leading-relaxed">
              Monitorea el porcentaje de coincidencia exacta entre la banda automática del sistema y la del profesor,
              identificando si la evaluación humana tiende a ser más estricta, concordante o permisiva.
            </p>
          </div>

          <div className="p-4 rounded-xl bg-uts-papel border border-uts-arena space-y-2">
            <div className="flex items-center gap-2">
              <FileSpreadsheet className="w-4 h-4 text-uts-verde-escudo" />
              <h4 className="text-xs font-heading font-bold text-uts-verde-oscuro">Exportación Documental</h4>
            </div>
            <p className="text-[11px] text-uts-gris leading-relaxed">
              Genera reportes descargables en <strong className="text-uts-verde-oscuro">Excel (.xlsx)</strong> estilizado
              y <strong className="text-uts-verde-oscuro">CSV</strong> con codificación UTF-8 BOM, listos para actas académicas
              y comités curriculares.
            </p>
          </div>
        </div>
      </div>

      {/* IA Generativa Desacoplada, Seguridad OWASP & Accesibilidad (Sprint 7) */}
      <div className="card p-6 bg-uts-blanco border-uts-arena shadow-sm space-y-5">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            <Bot className="w-5 h-5 text-uts-verde-escudo" />
            <h3 className="text-base font-heading font-bold text-uts-verde-oscuro">
              IA Generativa Desacoplada, Seguridad OWASP & Accesibilidad WCAG
            </h3>
          </div>
          <span className="badge bg-limon text-sobre-accion text-xs font-heading font-bold">
            Sprint 7
          </span>
        </div>

        <p className="text-xs text-uts-gris leading-relaxed">
          El Sprint 7 culmina el blindaje de seguridad, la resiliencia operativa y la inclusión tecnológica del sistema
          mediante tres pilares arquitectónicos:
        </p>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          <div className="p-4 rounded-xl bg-uts-papel border border-uts-arena space-y-2">
            <div className="flex items-center gap-2">
              <Sparkles className="w-4 h-4 text-uts-verde-escudo" />
              <h4 className="text-xs font-heading font-bold text-uts-verde-oscuro">IA Desacoplada (Gemini + Offline)</h4>
            </div>
            <p className="text-[11px] text-uts-gris leading-relaxed">
              Integración con <strong className="text-uts-verde-escudo">Google Gemini</strong> para reescritura
              asistida y síntesis Gherkin BDD, respaldada por un <strong className="text-uts-verde-oscuro">Motor Heurístico UTS 100% offline</strong> con
              reordenamiento canónico, sustitución de términos vagos y división atómica.
            </p>
          </div>

          <div className="p-4 rounded-xl bg-uts-papel border border-uts-arena space-y-2">
            <div className="flex items-center gap-2">
              <ShieldCheck className="w-4 h-4 text-uts-verde-escudo" />
              <h4 className="text-xs font-heading font-bold text-uts-verde-oscuro">Blindaje OWASP Top 10</h4>
            </div>
            <p className="text-[11px] text-uts-gris leading-relaxed">
              Rate limiting en memoria (120 req/min por IP), cabeceras de seguridad HTTP endurecidas
              (<code className="text-uts-verde-escudo font-semibold">CSP, HSTS, X-Frame-Options DENY, nosniff</code>), sanitización anti-XSS
              y detección de patrones de inyección de prompts (<code className="text-uts-verde-escudo">detect_prompt_injection</code>).
            </p>
          </div>

          <div className="p-4 rounded-xl bg-uts-papel border border-uts-arena space-y-2">
            <div className="flex items-center gap-2">
              <Eye className="w-4 h-4 text-uts-verde-escudo" />
              <h4 className="text-xs font-heading font-bold text-uts-verde-oscuro">Accesibilidad WCAG 2.1 AA</h4>
            </div>
            <p className="text-[11px] text-uts-gris leading-relaxed">
              Modo de alto contraste con ratio &gt; 7:1, soporte integral de atajos de teclado
              (<code className="text-uts-verde-escudo font-semibold">Alt+1..4, Alt+H, Alt+D, Alt+I, Alt+K</code>), foco visible y estructura semántica
              optimizada para lectores de pantalla.
            </p>
          </div>
        </div>
      </div>
    </div>
  )
}
