import React, { useState } from 'react'
import type { EvaluationResult } from '../types'
import {
  CheckCircle2,
  Lightbulb,
  Copy,
  Check,
  Layers,
  Sparkles,
  Search,
  Scale,
  ListChecks,
  ShieldAlert,
  Calculator,
  ChevronDown,
  ChevronUp,
  Wand2,
  Scissors,
  FileCheck,
  AlertTriangle,
} from 'lucide-react'
import { useAppStore } from '../store'

interface Props {
  result: EvaluationResult
  onSaveToProject?: () => void
  showSaveButton?: boolean
  onApplySuggestion?: (suggestedText: string, tipo: string) => void
}

export const EvaluationDashboard: React.FC<Props> = ({
  result,
  onSaveToProject,
  showSaveButton = false,
  onApplySuggestion,
}) => {
  const { addToast } = useAppStore()
  const [severityFilter, setSeverityFilter] = useState<'ALL' | 'CRÍTICO' | 'MAYOR' | 'MENOR'>('ALL')
  const [copied, setCopied] = useState(false)
  const [showExplanation, setShowExplanation] = useState(false)

  const {
    score_global,
    banda,
    icono_banda,
    scores_dimensiones,
    hallazgos,
    n_hallazgos_por_severidad,
    rubrica_version,
    catalogo_version,
    explicacion,
    analisis_criterios,
    sugerencias_plantilla,
  } = result

  // Color de banda institucional con estética Figma
  const getBandDetails = () => {
    switch (banda) {
      case 'Aprobada':
        return {
          bg: 'bg-hueco border-linea-fuerte text-enlace',
          ring: 'text-enlace stroke-enlace',
          gradient: 'from-[#C3D730] to-[#10B981]',
          title: 'Historia Aprobada',
          desc: 'Cumple con los estándares de calidad e INVEST requeridos por la rúbrica UTS.',
        }
      case 'Requiere revisión':
        return {
          bg: 'bg-amber-500/15 border-amber-500/30 text-amber-400',
          ring: 'text-amber-400 stroke-amber-400',
          gradient: 'from-amber-500 to-amber-700',
          title: 'Requiere Revisión',
          desc: 'Presenta oportunidades de mejora antes de ser aprobada para desarrollo.',
        }
      default:
        return {
          bg: 'bg-rose-500/15 border-rose-500/30 text-rose-400',
          ring: 'text-rose-400 stroke-rose-400',
          gradient: 'from-rose-500 to-rose-700',
          title: 'Historia Rechazada',
          desc: 'Presenta fallos críticos en estructura canónica, claridad o criterios Gherkin.',
        }
    }
  }

  const band = getBandDetails()

  // Dimensiones
  const dimensionsList = [
    {
      key: 'estructura',
      name: 'Estructura Canónica',
      sub: 'Como [rol], quiero [acción], para [beneficio]',
      score: scores_dimensiones.estructura,
      icon: <Layers className="w-4 h-4 text-blue-400" />,
    },
    {
      key: 'claridad',
      name: 'Claridad & Precisión',
      sub: 'Sin ambigüedades, vaguedad ni términos subjetivos',
      score: scores_dimensiones.claridad,
      icon: <Search className="w-4 h-4 text-cyan-400" />,
    },
    {
      key: 'atomicidad',
      name: 'Atomicidad (INVEST)',
      sub: 'Enfoque único sin acumulación de funciones dispares',
      score: scores_dimensiones.atomicidad,
      icon: <Sparkles className="w-4 h-4 text-indigo-400" />,
    },
    {
      key: 'estimabilidad',
      name: 'Estimabilidad',
      sub: 'Complejidad acotada y factible de dimensionar',
      score: scores_dimensiones.estimabilidad,
      icon: <Scale className="w-4 h-4 text-purple-400" />,
    },
    {
      key: 'criterios_ac',
      name: 'Criterios de Aceptación',
      sub: 'Escenarios Dado / Cuando / Entonces (Gherkin)',
      score: scores_dimensiones.criterios_ac,
      icon: <ListChecks className="w-4 h-4 text-emerald-400" />,
    },
  ]

  // Filtrado de hallazgos
  const filteredFindings = hallazgos.filter((f) => {
    if (severityFilter === 'ALL') return true
    return f.severidad === severityFilter
  })

  const getScoreColor = (score: number) => {
    if (score >= 80) return 'text-emerald-400 bg-emerald-500'
    if (score >= 60) return 'text-amber-400 bg-amber-500'
    return 'text-rose-400 bg-rose-500'
  }

  // Copiar reporte en Markdown
  const handleCopyReport = () => {
    const textReport = `*Reporte de Calidad HU-CHECK UTS*
Puntaje Global: ${score_global.toFixed(1)}/100 (${banda} ${icono_banda})
Rúbrica: v${rubrica_version} ${catalogo_version ? `· Catálogo: v${catalogo_version}` : ''}

Dimensiones:
- Estructura: ${scores_dimensiones.estructura}/100
- Claridad: ${scores_dimensiones.claridad}/100
- Atomicidad: ${scores_dimensiones.atomicidad}/100
- Estimabilidad: ${scores_dimensiones.estimabilidad}/100
- Criterios de Aceptación: ${scores_dimensiones.criterios_ac}/100

Hallazgos (${hallazgos.length}):
${hallazgos.map((h, i) => `${i + 1}. [${h.severidad}] ${h.nombre}: ${h.mensaje} (-${h.impacto_dimension || 0} pts dim) -> Sugerencia: ${h.sugerencia}`).join('\n')}
`
    navigator.clipboard.writeText(textReport)
    setCopied(true)
    addToast('success', 'Reporte copiado al portapapeles')
    setTimeout(() => setCopied(false), 2500)
  }

  return (
    <div className="space-y-6 animate-fade-in">
      {/* 1. Header con Puntaje Global y Banda Institucional UTS */}
      <div className="card p-6 border-uts-arena bg-uts-blanco shadow-uts-card relative overflow-hidden border-l-4 border-l-uts-verde-escudo">
        {/* Glow de fondo institucional */}
        <div
          className={`absolute -right-20 -top-20 w-72 h-72 rounded-full blur-3xl opacity-10 bg-gradient-to-br ${band.gradient}`}
        />

        <div className="flex flex-col md:flex-row items-center justify-between gap-6 relative z-10">
          {/* Bloque Score Circular */}
          <div className="flex items-center gap-6">
            <div className="relative flex items-center justify-center">
              {/* SVG Circular Gauge */}
              <svg className="w-28 h-28 transform -rotate-90">
                <circle
                  cx="56"
                  cy="56"
                  r="46"
                  stroke="currentColor"
                  strokeWidth="8"
                  className="text-uts-arena"
                  fill="transparent"
                />
                <circle
                  cx="56"
                  cy="56"
                  r="46"
                  stroke="currentColor"
                  strokeWidth="8"
                  strokeDasharray={289}
                  strokeDashoffset={289 - (289 * score_global) / 100}
                  strokeLinecap="round"
                  className={`${band.ring} transition-all duration-1000 ease-out`}
                  fill="transparent"
                />
              </svg>
              <div className="absolute inset-0 flex flex-col items-center justify-center text-center">
                <span className="text-3xl font-heading font-extrabold tracking-tight text-tinta">
                  {score_global.toFixed(0)}
                </span>
                <span className="uts-cejilla text-[9px] text-uts-gris">/ 100</span>
              </div>
            </div>

            <div>
              <div className="flex flex-wrap items-center gap-2 mb-1">
                <span className={`badge ${band.bg} text-sm px-3 py-1 font-heading font-bold flex items-center gap-1.5`}>
                  <span>{icono_banda}</span>
                  <span>{band.title}</span>
                </span>
                <span className="text-xs text-uts-gris px-2 py-0.5 rounded bg-uts-papel border border-uts-arena">
                  Rúbrica v{rubrica_version}
                </span>
                {catalogo_version && (
                  <span className="text-xs text-uts-morado px-2 py-0.5 rounded bg-uts-morado/10 border border-uts-morado/20 font-semibold">
                    Catálogo v{catalogo_version}
                  </span>
                )}
              </div>
              <p className="text-xs sm:text-sm text-uts-gris max-w-md">{band.desc}</p>
            </div>
          </div>

          {/* Hallazgos pills & botones de acción */}
          <div className="flex flex-col sm:flex-row items-center gap-4 w-full md:w-auto justify-end">
            <div className="flex items-center gap-2 bg-uts-papel p-2 rounded-xl border border-uts-arena">
              <span className="uts-cejilla text-uts-gris px-1">Severidad:</span>
              <span className="badge badge-critical text-xs">
                {n_hallazgos_por_severidad.CRÍTICO} Críticos
              </span>
              <span className="badge badge-mayor text-xs">
                {n_hallazgos_por_severidad.MAYOR} Mayores
              </span>
              <span className="badge badge-menor text-xs">
                {n_hallazgos_por_severidad.MENOR} Menores
              </span>
            </div>

            <div className="flex items-center gap-2">
              <button
                onClick={() => setShowExplanation(!showExplanation)}
                className={`btn-secondary text-xs px-3 py-2 flex items-center gap-1.5 transition-all ${
                  showExplanation ? 'bg-blue-600/20 border-blue-500/40 text-blue-300' : ''
                }`}
                title="Ver fórmula matemática explicada"
              >
                <Calculator className="w-3.5 h-3.5" />
                <span className="hidden sm:inline">Explicación</span>
                {showExplanation ? (
                  <ChevronUp className="w-3.5 h-3.5" />
                ) : (
                  <ChevronDown className="w-3.5 h-3.5" />
                )}
              </button>

              <button
                onClick={handleCopyReport}
                className="btn-secondary text-xs px-3 py-2 flex items-center gap-1.5"
                title="Copiar reporte resumen"
              >
                {copied ? <Check className="w-3.5 h-3.5 text-emerald-400" /> : <Copy className="w-3.5 h-3.5" />}
                <span>{copied ? 'Copiado' : 'Copiar'}</span>
              </button>

              {showSaveButton && onSaveToProject && (
                <button
                  onClick={onSaveToProject}
                  className="btn-primary text-xs px-3.5 py-2 flex items-center gap-1.5"
                >
                  <Sparkles className="w-3.5 h-3.5" />
                  <span>Guardar en Proyecto</span>
                </button>
              )}
            </div>
          </div>
        </div>
      </div>

      {/* 2. Sección Puntuación Explicable (Sprint 3) */}
      {showExplanation && explicacion && (
        <div className="card p-6 bg-uts-blanco border-uts-arena shadow-uts-card animate-fade-in space-y-4">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 border-b border-uts-arena pb-3">
            <div>
              <h3 className="text-sm font-bold font-heading text-uts-verde-oscuro flex items-center gap-2">
                <Calculator className="w-4 h-4 text-uts-verde-escudo" />
                <span>Puntuación Explicable — Cálculo Matemático Ponderado</span>
              </h3>
              <p className="text-xs text-uts-gris font-mono mt-0.5">
                {explicacion.formula}
              </p>
            </div>
            <div className="text-right">
              <span className="text-xs text-uts-gris">Pérdida total de puntaje:</span>{' '}
              <span className="font-bold text-rose-600 font-mono">
                -{explicacion.perdida_total.toFixed(1)} pts
              </span>
            </div>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-5 gap-3">
            {explicacion.dimensiones.map((dim) => (
              <div
                key={dim.dimension}
                className="p-3 rounded-xl bg-uts-papel border border-uts-arena space-y-2 flex flex-col justify-between"
              >
                <div>
                  <div className="flex items-center justify-between text-xs mb-1">
                    <span className="font-bold font-heading text-uts-tinta capitalize">{dim.dimension}</span>
                    <span className="text-[10px] text-uts-verde-escudo font-mono font-bold">
                      {(dim.peso * 100).toFixed(0)}%
                    </span>
                  </div>
                  <div className="text-[11px] text-uts-gris">
                    Base: <strong className="text-uts-tinta">{dim.score.toFixed(0)}/100</strong>
                  </div>
                  <div className="text-[11px] text-uts-gris">
                    Aporte: <strong className="text-uts-verde-escudo">+{dim.contribucion.toFixed(1)} pts</strong>
                  </div>
                  {dim.perdida > 0 && (
                    <div className="text-[11px] text-rose-600">
                      Pérdida: <strong>-{dim.perdida.toFixed(1)} pts</strong>
                    </div>
                  )}
                </div>

                {dim.reglas_aplicadas.length > 0 && (
                  <div className="pt-2 border-t border-uts-arena space-y-1">
                    <span className="text-[10px] text-uts-gris uppercase font-heading font-semibold block">
                      Reglas aplicadas:
                    </span>
                    {dim.reglas_aplicadas.map((r) => (
                      <div
                        key={r.id_regla}
                        className="text-[10px] flex items-center justify-between text-uts-tinta font-mono"
                      >
                        <span className="text-amber-800 font-semibold">{r.id_regla}</span>
                        <span className="text-rose-600">-{r.impacto_dimension} dim</span>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            ))}
          </div>
        </div>
      )}

      {/* 3. Desglose de las 5 Dimensiones */}
      <div>
        <h3 className="uts-cejilla text-uts-gris mb-3 flex items-center gap-2">
          <Layers className="w-4 h-4 text-uts-verde-escudo" /> Desglose por Dimensiones de Calidad (INVEST)
        </h3>
        <div className="grid grid-cols-1 md:grid-cols-5 gap-3">
          {dimensionsList.map((dim) => {
            const scoreClass = getScoreColor(dim.score)
            return (
              <div
                key={dim.key}
                className="card p-3.5 bg-uts-blanco border-uts-arena hover:border-uts-borde shadow-uts-card transition-all flex flex-col justify-between"
              >
                <div>
                  <div className="flex items-center justify-between mb-1.5">
                    <div className="flex items-center gap-2">
                      <div className="p-1 rounded bg-uts-papel border border-uts-arena">{dim.icon}</div>
                      <span className="text-xs font-heading font-bold text-uts-tinta">{dim.name}</span>
                    </div>
                  </div>
                  <p className="text-[10px] text-uts-gris line-clamp-2 mb-3">{dim.sub}</p>
                </div>

                <div>
                  <div className="flex items-baseline justify-between text-xs mb-1">
                    <span className="uts-cejilla text-[9px] text-uts-gris">Puntaje</span>
                    <span className={`font-bold font-heading ${scoreClass.split(' ')[0]}`}>
                      {dim.score.toFixed(0)}%
                    </span>
                  </div>
                  {/* Progress bar */}
                  <div className="score-bar">
                    <div
                      className={`score-bar-fill ${scoreClass.split(' ')[1]}`}
                      style={{ width: `${dim.score}%` }}
                    />
                  </div>
                </div>
              </div>
            )
          })}
        </div>
      </div>

      {/* 4. Explorador de Hallazgos y Sugerencias */}
      <div className="card p-6 bg-uts-blanco border-uts-arena shadow-uts-card">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 mb-5 border-b border-uts-arena pb-4">
          <div>
            <h3 className="text-base font-heading font-bold text-tinta flex items-center gap-2">
              <ShieldAlert className="w-5 h-5 text-uts-verde-escudo" />
              <span>Hallazgos y Recomendaciones de Mejora</span>
              <span className="text-xs px-2 py-0.5 rounded-full bg-uts-papel text-uts-verde-escudo border border-uts-arena font-bold ml-1">
                {hallazgos.length}
              </span>
            </h3>
            <p className="text-xs text-uts-gris mt-0.5">
              Recomendaciones automáticas basadas en NLP para perfeccionar tu historia
            </p>
          </div>

          {/* Filtros de severidad */}
          <div className="flex items-center gap-1.5 bg-uts-papel p-1 rounded-xl border border-uts-arena">
            {(['ALL', 'CRÍTICO', 'MAYOR', 'MENOR'] as const).map((sev) => {
              const active = severityFilter === sev
              return (
                <button
                  key={sev}
                  onClick={() => setSeverityFilter(sev)}
                  className={`px-2.5 py-1 rounded-lg text-xs font-heading font-bold transition-all ${
                    active
                      ? 'bg-uts-verde-escudo text-sobre-accion shadow-sm'
                      : 'text-uts-gris hover:text-tinta'
                  }`}
                >
                  {sev === 'ALL' ? 'Todos' : sev}
                </button>
              )
            })}
          </div>
        </div>

        {/* Lista de hallazgos */}
        {filteredFindings.length === 0 ? (
          <div className="text-center py-10 bg-uts-papel rounded-xl border border-dashed border-uts-arena">
            <CheckCircle2 className="w-10 h-10 text-uts-verde-escudo mx-auto mb-2 opacity-90" />
            <p className="text-sm font-semibold font-heading text-uts-tinta">
              {hallazgos.length === 0
                ? '¡Excelente! No se encontraron problemas de calidad en esta historia.'
                : 'No hay hallazgos con el filtro seleccionado.'}
            </p>
            <p className="text-xs text-uts-gris mt-1 max-w-sm mx-auto font-sans">
              La historia cumple con las reglas sintácticas y estándares INVEST institucionales.
            </p>
          </div>
        ) : (
          <div className="space-y-3">
            {filteredFindings.map((finding, idx) => {
              const isCrit = finding.severidad === 'CRÍTICO'
              const isMay = finding.severidad === 'MAYOR'
              return (
                <div
                  key={`${finding.id_regla}-${idx}`}
                  className={`p-4 rounded-xl border transition-all ${
                    isCrit
                      ? 'bg-arcilla-fondo border-arcilla'
                      : isMay
                      ? 'bg-ocre-fondo border-ocre'
                      : 'bg-hueco border-linea-fuerte'
                  }`}
                >
                  <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 mb-2">
                    <div className="flex items-center gap-2">
                      <span className="font-mono text-xs px-2 py-0.5 rounded bg-uts-blanco border border-uts-arena text-uts-tinta font-bold shadow-2xs">
                        {finding.id_regla}
                      </span>
                      <h4 className="text-sm font-bold font-heading text-tinta">{finding.nombre}</h4>
                    </div>

                    <div className="flex items-center gap-2">
                      <span className="text-[11px] text-uts-gris capitalize">
                        Dimensión: <strong className="text-uts-tinta">{finding.dimension}</strong>
                      </span>
                      {finding.impacto_dimension !== undefined && (
                        <span className="text-[11px] font-mono px-2 py-0.5 rounded bg-[#3D1818] border border-arcilla text-arcilla font-semibold">
                          -{finding.impacto_dimension} pts
                        </span>
                      )}
                      <span
                        className={`badge ${
                          isCrit ? 'badge-critical' : isMay ? 'badge-mayor' : 'badge-menor'
                        }`}
                      >
                        {finding.severidad}
                      </span>
                    </div>
                  </div>

                  <p className="text-xs sm:text-sm text-uts-tinta mb-3 font-sans leading-relaxed">{finding.mensaje}</p>

                  {/* Valor detectado */}
                  {finding.valor_detectado && (
                    <div className="mb-3 inline-flex items-center gap-2 px-2.5 py-1 rounded bg-uts-blanco border border-uts-arena text-xs text-uts-tinta shadow-2xs">
                      <span className="text-uts-gris font-medium">Texto detectado:</span>
                      <code className="text-amber-300 font-mono font-bold bg-ocre-fondo px-1.5 py-0.5 rounded border border-ocre">
                        "{finding.valor_detectado}"
                      </code>
                    </div>
                  )}

                  {/* Sugerencia concreta */}
                  <div className="p-3 rounded-lg bg-uts-blanco border border-uts-arena flex items-start gap-2.5 shadow-2xs">
                    <Lightbulb className="w-4 h-4 text-amber-400 shrink-0 mt-0.5" />
                    <div>
                      <span className="text-[11px] font-bold font-heading text-amber-400 uppercase tracking-wider block mb-0.5">
                        Cómo corregirlo
                      </span>
                      <p className="text-xs text-uts-tinta leading-relaxed font-sans">
                        {finding.sugerencia}
                      </p>
                    </div>
                  </div>
                </div>
              )
            })}
          </div>
        )}
      </div>

      {/* 5. Sección de Análisis BDD de Criterios de Aceptación (Sprint 4) */}
      {analisis_criterios && analisis_criterios.length > 0 && (
        <div className="card p-6 bg-uts-blanco border-uts-arena shadow-uts-card space-y-4 animate-fade-in">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 border-b border-uts-arena pb-3">
            <div>
              <h3 className="text-sm font-bold font-heading text-tinta flex items-center gap-2">
                <FileCheck className="w-4 h-4 text-uts-verde-escudo" />
                <span>Análisis BDD de Criterios de Aceptación (Gherkin)</span>
              </h3>
              <p className="text-xs text-uts-gris mt-0.5">
                Evaluación individual de cláusulas Dado / Cuando / Entonces y comprobabilidad técnica.
              </p>
            </div>
            <span className="badge bg-limon text-enlace border border-uts-verde-escudo/30 text-xs font-semibold self-start sm:self-auto">
              {analisis_criterios.filter((c) => c.estado_bdd === 'COMPLETO').length} de{' '}
              {analisis_criterios.length} Criterios BDD Válidos
            </span>
          </div>

          <div className="space-y-3">
            {analisis_criterios.map((c) => {
              const isOk = c.estado_bdd === 'COMPLETO'
              const isIncomplete = c.estado_bdd === 'INCOMPLETO'
              return (
                <div
                  key={c.indice}
                  className={`p-4 rounded-xl border transition-all ${
                    isOk
                      ? 'bg-oliva-fondo border-oliva'
                      : isIncomplete
                      ? 'bg-ocre-fondo border-ocre'
                      : 'bg-arcilla-fondo border-arcilla'
                  }`}
                >
                  <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 mb-2">
                    <div className="flex items-center gap-2">
                      <span className="w-6 h-6 rounded-lg bg-uts-blanco border border-uts-arena flex items-center justify-center font-bold text-xs text-uts-tinta shadow-2xs">
                        #{c.indice}
                      </span>
                      <span
                        className={`badge text-[11px] font-bold ${
                          isOk
                            ? 'badge-approved'
                            : isIncomplete
                            ? 'badge-review'
                            : 'badge-rejected'
                        }`}
                      >
                        {isOk
                          ? '✅ Gherkin BDD Completo'
                          : isIncomplete
                          ? '⚠️ Cláusula BDD Incompleta'
                          : '❌ Prosa Informal (No BDD)'}
                      </span>
                    </div>

                    {c.sugerencia_bdd && !isOk && (
                      <button
                        onClick={() => {
                          navigator.clipboard.writeText(c.sugerencia_bdd!)
                          addToast('success', `Criterio #${c.indice} sugerido copiado al portapapeles`)
                        }}
                        className="btn-secondary text-[11px] py-1 px-2.5 flex items-center gap-1 self-start sm:self-auto"
                        title="Copiar reescritura sugerida en formato Dado/Cuando/Entonces"
                      >
                        <Copy className="w-3 h-3 text-uts-verde-escudo" />
                        <span>Copiar BDD Sugerido</span>
                      </button>
                    )}
                  </div>

                  <p className="text-xs text-uts-tinta mb-3 font-mono bg-uts-papel p-2.5 rounded-lg border border-uts-arena leading-relaxed">
                    {c.texto}
                  </p>

                  {/* Desglose de cláusulas Dado/Cuando/Entonces */}
                  {c.es_gherkin && (
                    <div className="grid grid-cols-1 sm:grid-cols-3 gap-2 text-xs">
                      <div
                        className={`p-2.5 rounded-lg border ${
                          c.clausulas.dado
                            ? 'bg-[#0E1B2E] border-linea-fuerte text-[#DBEAFE]'
                            : 'bg-arcilla-fondo border-arcilla text-arcilla'
                        }`}
                      >
                        <span className="font-bold text-[10px] uppercase block tracking-wider text-tinta mb-0.5">
                          [DADO / Precondición]
                        </span>
                        <span className="text-[11px] leading-tight">
                          {c.clausulas.dado || '⚠️ Falta contexto inicial («Dado que»)'}
                        </span>
                      </div>

                      <div
                        className={`p-2.5 rounded-lg border ${
                          c.clausulas.cuando
                            ? 'bg-[#10152F] border-[#252F6E] text-[#E0E7FF]'
                            : 'bg-arcilla-fondo border-arcilla text-arcilla'
                        }`}
                      >
                        <span className="font-bold text-[10px] uppercase block tracking-wider text-[#A5B4FC] mb-0.5">
                          [CUANDO / Acción]
                        </span>
                        <span className="text-[11px] leading-tight">
                          {c.clausulas.cuando || '⚠️ Falta evento o acción («Cuando»)'}
                        </span>
                      </div>

                      <div
                        className={`p-2.5 rounded-lg border ${
                          c.clausulas.entonces
                            ? 'bg-oliva-fondo border-oliva text-[#D1FAE5]'
                            : 'bg-arcilla-fondo border-arcilla text-arcilla'
                        }`}
                      >
                        <span className="font-bold text-[10px] uppercase block tracking-wider text-oliva mb-0.5">
                          [ENTONCES / Verificación]
                        </span>
                        <span className="text-[11px] leading-tight">
                          {c.clausulas.entonces || '⚠️ Falta resultado esperado («Entonces»)'}
                        </span>
                      </div>
                    </div>
                  )}

                  {/* Advertencia de términos vagos */}
                  {c.terminos_vagos && c.terminos_vagos.length > 0 && (
                    <div className="mt-2.5 p-2 rounded-lg bg-ocre-fondo border border-ocre flex items-center gap-2 text-xs text-[#FDE68A]">
                      <AlertTriangle className="w-3.5 h-3.5 text-amber-400 shrink-0" />
                      <span>
                        Términos ambiguos en este criterio:{' '}
                        <strong className="text-amber-300">
                          {c.terminos_vagos.map((t) => `«${t.termino}»`).join(', ')}
                        </strong>
                        . Recomendación: cuantificar con valores exactos.
                      </span>
                    </div>
                  )}
                </div>
              )
            })}
          </div>
        </div>
      )}

      {/* 6. Sección de Sugerencias por Plantilla (Sprint 4 - 1 Clic) */}
      {sugerencias_plantilla && sugerencias_plantilla.length > 0 && (
        <div className="card p-6 bg-uts-blanco border-uts-arena shadow-uts-card space-y-4 animate-fade-in">
          <div className="flex items-center justify-between border-b border-uts-arena pb-3">
            <div>
              <h3 className="text-sm font-bold font-heading text-uts-verde-oscuro flex items-center gap-2">
                <Wand2 className="w-4 h-4 text-uts-verde-escudo" />
                <span>Sugerencias de Redacción por Plantilla (1 Clic)</span>
              </h3>
              <p className="text-xs text-uts-gris mt-0.5">
                Plantillas automatizadas listas para aplicar y mejorar la puntuación de calidad al instante.
              </p>
            </div>
            <span className="badge bg-uts-morado/10 text-uts-morado border border-uts-morado/25 text-xs font-semibold">
              {sugerencias_plantilla.length} Sugerencia(s) Disponible(s)
            </span>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
            {sugerencias_plantilla.map((sug) => {
              const isAtomic = sug.tipo === 'ATOMICIDAD'
              const isBDD = sug.tipo === 'BDD_CRITERIO'

              return (
                <div
                  key={sug.id}
                  className="p-4 rounded-xl bg-uts-papel border border-uts-arena hover:border-uts-verde-escudo/40 transition-all flex flex-col justify-between space-y-3"
                >
                  <div className="space-y-1.5">
                    <div className="flex items-center justify-between gap-2">
                      <span className="badge bg-uts-blanco text-uts-verde-oscuro border border-uts-arena text-[10px] py-0 px-2 font-mono font-bold shadow-2xs">
                        {sug.tipo}
                      </span>
                      <span className="text-[11px] text-uts-gris font-medium capitalize">
                        {sug.accion.replace('_', ' ')}
                      </span>
                    </div>
                    <h4 className="text-sm font-bold font-heading text-uts-verde-oscuro flex items-center gap-1.5">
                      {isAtomic ? (
                        <Scissors className="w-3.5 h-3.5 text-amber-400" />
                      ) : isBDD ? (
                        <FileCheck className="w-3.5 h-3.5 text-uts-verde-escudo" />
                      ) : (
                        <Sparkles className="w-3.5 h-3.5 text-blue-400" />
                      )}
                      <span>{sug.titulo}</span>
                    </h4>
                    <p className="text-xs text-uts-gris leading-relaxed font-sans">
                      {sug.descripcion}
                    </p>

                    {/* Previsualización del texto sugerido */}
                    <div className="p-2.5 rounded-lg bg-uts-blanco border border-uts-arena font-mono text-xs text-uts-verde-escudo whitespace-pre-line leading-relaxed shadow-2xs">
                      {sug.texto_sugerido}
                    </div>
                  </div>

                  <div className="flex items-center justify-end gap-2 pt-2 border-t border-uts-arena">
                    <button
                      type="button"
                      onClick={() => {
                        navigator.clipboard.writeText(sug.texto_sugerido)
                        addToast('success', 'Sugerencia copiada al portapapeles')
                      }}
                      className="btn-secondary text-xs py-1.5 px-3 flex items-center gap-1.5"
                      title="Copiar texto sugerido"
                    >
                      <Copy className="w-3 h-3 text-uts-gris" />
                      <span>Copiar</span>
                    </button>

                    {onApplySuggestion && (
                      <button
                        type="button"
                        onClick={() => {
                          onApplySuggestion(sug.texto_sugerido, sug.tipo)
                          addToast('success', '¡Plantilla aplicada al editor!')
                        }}
                        className="btn-primary text-xs py-1.5 px-3.5 flex items-center gap-1.5"
                      >
                        <Sparkles className="w-3 h-3 text-enlace" />
                        <span>Aplicar al Editor</span>
                      </button>
                    )}
                  </div>
                </div>
              )
            })}
          </div>
        </div>
      )}
    </div>
  )
}
