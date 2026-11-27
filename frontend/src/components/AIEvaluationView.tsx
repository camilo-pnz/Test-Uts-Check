import React, { useState } from 'react'
import type { EvaluateStoryWithAIResponse } from '../types'
import {
  Sparkles,
  Bot,
  CheckCircle2,
  Lightbulb,
  Copy,
  Check,
  Zap,
  Bookmark,
  Layers,
  FileCheck2,
  TrendingUp,
  Scale,
} from 'lucide-react'
import { useAppStore } from '../store'

interface AIEvaluationViewProps {
  result: EvaluateStoryWithAIResponse
  storyText: string
  criteria?: string[]
  onSaveToProject?: () => void
  showSaveButton?: boolean
}

export const AIEvaluationView: React.FC<AIEvaluationViewProps> = ({
  result,
  storyText,
  criteria,
  onSaveToProject,
  showSaveButton = true,
}) => {
  const { addToast } = useAppStore()
  const [copied, setCopied] = useState(false)

  const {
    score_global,
    banda,
    icono_banda,
    scores_dimensiones,
    analisis_cualitativo,
    fortalezas,
    recomendaciones,
    proveedor_usado,
    latencia_ms,
  } = result

  const getBandStyles = () => {
    switch (banda) {
      case 'Aprobada':
        return {
          bg: 'badge-approved',
          gradient: 'from-uts-verde-escudo to-uts-verde-oscuro',
          ring: 'text-uts-verde-escudo',
          desc: 'Excelente calidad semántica y pedagógica según la IA institucional.',
        }
      case 'Requiere revisión':
        return {
          bg: 'badge-review',
          gradient: 'from-amber-600 to-amber-700',
          ring: 'text-amber-600',
          desc: 'Contiene valor pero requiere ajustes en claridad o criterios de aceptación.',
        }
      default:
        return {
          bg: 'badge-rejected',
          gradient: 'from-rose-600 to-rose-700',
          ring: 'text-rose-600',
          desc: 'Requiere reescritura sustancial para alinearse con INVEST y el estándar UTS.',
        }
    }
  }

  const band = getBandStyles()
  const criteriosScore = scores_dimensiones.criterios_ac ?? scores_dimensiones.criterios ?? 0
  const estimabilidadScore = scores_dimensiones.estimabilidad ?? 0

  const handleCopySummary = () => {
    const critSection =
      criteria && criteria.length > 0
        ? `\nCriterios de Aceptación Evaluados (${criteria.length}):\n${criteria.map((c, i) => `${i + 1}. ${c}`).join('\n')}\n`
        : '\nCriterios de Aceptación Evaluados: Ninguno (0)\n'

    const text = `--- EVALUACIÓN IA GENERATIVA (HU-CHECK UTS) ---
Score Global: ${score_global.toFixed(1)}/100 (${banda})
Proveedor: ${proveedor_usado} (${latencia_ms} ms)
${critSection}
Dimensiones:
- Estructura: ${scores_dimensiones.estructura ?? 'N/A'}/100
- Claridad: ${scores_dimensiones.claridad ?? 'N/A'}/100
- Atomicidad: ${scores_dimensiones.atomicidad ?? 'N/A'}/100
- Estimabilidad: ${estimabilidadScore}/100
- Criterios BDD: ${criteriosScore}/100

Análisis Cualitativo:
${analisis_cualitativo}

Fortalezas:
${fortalezas.map((f) => `- ${f}`).join('\n')}

Recomendaciones:
${recomendaciones.map((r) => `- ${r}`).join('\n')}
`
    navigator.clipboard.writeText(text)
    setCopied(true)
    addToast('success', 'Reporte cualitativo de la IA copiado al portapapeles.')
    setTimeout(() => setCopied(false), 2000)
  }

  return (
    <div className="space-y-6 animate-fade-in">
      {/* Tarjeta Principal de Calificación IA */}
      <div className="card p-6 sm:p-8 bg-uts-blanco border-uts-arena shadow-uts-card relative overflow-hidden">
        {/* Glow de fondo institucional */}
        <div className="absolute top-0 right-0 -mr-20 -mt-20 w-80 h-80 bg-limon rounded-full blur-3xl pointer-events-none" />

        {/* Resumen de texto y criterios evaluados */}
        {storyText && (
          <div className="mb-6 p-4 rounded-xl bg-uts-papel border border-uts-arena text-xs text-uts-tinta space-y-2">
            <div>
              <span className="text-uts-gris font-heading font-bold block mb-1 uppercase tracking-wider text-[11px]">
                Historia Evaluada:
              </span>
              <p className="italic text-uts-tinta font-sans text-sm">{storyText}</p>
            </div>
            {criteria && criteria.length > 0 ? (
              <div className="pt-2 border-t border-uts-arena/60 space-y-1.5">
                <span className="text-xs text-uts-verde-escudo block font-mono font-bold">
                  ✓ {criteria.length} criterio(s) de aceptación BDD analizado(s):
                </span>
                <ul className="space-y-1 pl-1">
                  {criteria.map((c, idx) => (
                    <li key={idx} className="text-xs text-uts-tinta font-mono flex items-start gap-1.5">
                      <span className="text-uts-verde-escudo font-bold">{idx + 1}.</span>
                      <span>{c}</span>
                    </li>
                  ))}
                </ul>
              </div>
            ) : (
              <span className="text-xs text-amber-500 mt-2 block font-mono font-medium">
                ⚠️ Sin criterios de aceptación configurados (0 escenarios BDD enviados a la IA)
              </span>
            )}
          </div>
        )}

        <div className="flex flex-col md:flex-row md:items-center justify-between gap-6 relative z-10">
          {/* Lado izquierdo: Score y Banda */}
          <div className="flex items-center gap-6">
            <div className="relative flex items-center justify-center">
              <div
                className={`w-28 h-28 rounded-2xl bg-gradient-to-br ${band.gradient} flex flex-col items-center justify-center text-tinta shadow-md`}
              >
                <span className="text-3xl sm:text-4xl font-black font-heading tracking-tight">
                  {score_global.toFixed(0)}
                </span>
                <span className="text-[11px] font-medium uppercase tracking-wider text-tinta/90">
                  / 100 pts
                </span>
              </div>
            </div>

            <div className="space-y-1.5">
              <div className="flex items-center gap-2">
                <span
                  className={`badge px-3 py-1 rounded-full text-xs font-bold border flex items-center gap-1.5 ${band.bg}`}
                >
                  <span>{icono_banda || '✨'}</span>
                  <span>{banda}</span>
                </span>
                <span className="badge bg-uts-morado/10 text-uts-morado border border-uts-morado/25 text-[11px] font-semibold flex items-center gap-1">
                  <Bot className="w-3 h-3 text-uts-morado" /> Motor IA
                </span>
              </div>
              <h2 className="text-xl sm:text-2xl font-bold font-heading text-uts-verde-oscuro tracking-tight">
                Calificación Semántica por IA
              </h2>
              <p className="text-xs sm:text-sm text-uts-gris max-w-md">{band.desc}</p>
            </div>
          </div>

          {/* Lado derecho: Meta información y Botones */}
          <div className="flex flex-col sm:flex-row md:flex-col items-start md:items-end gap-3 border-t md:border-t-0 border-uts-arena pt-4 md:pt-0">
            <div className="flex items-center gap-2 text-xs text-uts-gris bg-uts-papel px-3 py-1.5 rounded-xl border border-uts-arena">
              <Zap className="w-3.5 h-3.5 text-amber-500" />
              <span className="font-semibold text-uts-tinta">{proveedor_usado}</span>
              <span className="text-uts-gris">·</span>
              <span className="text-uts-verde-escudo font-mono font-medium">{latencia_ms} ms</span>
            </div>

            <div className="flex items-center gap-2">
              <button
                type="button"
                onClick={handleCopySummary}
                className="btn-secondary text-xs px-3.5 py-2 flex items-center gap-1.5"
                title="Copiar reporte completo al portapapeles"
              >
                {copied ? <Check className="w-3.5 h-3.5 text-uts-verde-escudo" /> : <Copy className="w-3.5 h-3.5 text-uts-gris" />}
                <span>{copied ? 'Copiado' : 'Copiar Reporte'}</span>
              </button>

              {showSaveButton && onSaveToProject && (
                <button
                  type="button"
                  onClick={onSaveToProject}
                  className="btn-primary text-xs px-3.5 py-2 flex items-center gap-1.5"
                >
                  <Bookmark className="w-3.5 h-3.5 text-enlace" />
                  <span>Guardar Historia</span>
                </button>
              )}
            </div>
          </div>
        </div>

        {/* Desglose de Dimensiones Evaluadas por IA */}
        <div className="mt-8 pt-6 border-t border-uts-arena grid grid-cols-2 sm:grid-cols-5 gap-4">
          <div className="p-3.5 rounded-xl bg-uts-papel border border-uts-arena space-y-1.5">
            <div className="flex items-center justify-between text-xs text-uts-gris">
              <span className="flex items-center gap-1.5 font-medium text-uts-tinta">
                <Layers className="w-3.5 h-3.5 text-blue-400" /> Estructura
              </span>
              <span className="font-bold font-heading text-uts-tinta">
                {scores_dimensiones.estructura ?? 0}
              </span>
            </div>
            <div className="w-full bg-uts-arena/60 rounded-full h-1.5 overflow-hidden">
              <div
                className="bg-blue-600 h-1.5 rounded-full transition-all duration-500"
                style={{ width: `${Math.min(100, scores_dimensiones.estructura ?? 0)}%` }}
              />
            </div>
          </div>

          <div className="p-3.5 rounded-xl bg-uts-papel border border-uts-arena space-y-1.5">
            <div className="flex items-center justify-between text-xs text-uts-gris">
              <span className="flex items-center gap-1.5 font-medium text-uts-tinta">
                <Sparkles className="w-3.5 h-3.5 text-amber-600" /> Claridad
              </span>
              <span className="font-bold font-heading text-uts-tinta">
                {scores_dimensiones.claridad ?? 0}
              </span>
            </div>
            <div className="w-full bg-uts-arena/60 rounded-full h-1.5 overflow-hidden">
              <div
                className="bg-amber-500 h-1.5 rounded-full transition-all duration-500"
                style={{ width: `${Math.min(100, scores_dimensiones.claridad ?? 0)}%` }}
              />
            </div>
          </div>

          <div className="p-3.5 rounded-xl bg-uts-papel border border-uts-arena space-y-1.5">
            <div className="flex items-center justify-between text-xs text-uts-gris">
              <span className="flex items-center gap-1.5 font-medium text-uts-tinta">
                <TrendingUp className="w-3.5 h-3.5 text-uts-morado" /> Atomicidad
              </span>
              <span className="font-bold font-heading text-uts-tinta">
                {scores_dimensiones.atomicidad ?? 0}
              </span>
            </div>
            <div className="w-full bg-uts-arena/60 rounded-full h-1.5 overflow-hidden">
              <div
                className="bg-uts-morado h-1.5 rounded-full transition-all duration-500"
                style={{ width: `${Math.min(100, scores_dimensiones.atomicidad ?? 0)}%` }}
              />
            </div>
          </div>

          <div className="p-3.5 rounded-xl bg-uts-papel border border-uts-arena space-y-1.5">
            <div className="flex items-center justify-between text-xs text-uts-gris">
              <span className="flex items-center gap-1.5 font-medium text-uts-tinta">
                <Scale className="w-3.5 h-3.5 text-cyan-400" /> Estimabilidad
              </span>
              <span className="font-bold font-heading text-uts-tinta">
                {estimabilidadScore}
              </span>
            </div>
            <div className="w-full bg-uts-arena/60 rounded-full h-1.5 overflow-hidden">
              <div
                className="bg-cyan-500 h-1.5 rounded-full transition-all duration-500"
                style={{ width: `${Math.min(100, estimabilidadScore)}%` }}
              />
            </div>
          </div>

          <div className="p-3.5 rounded-xl bg-uts-papel border border-uts-arena space-y-1.5">
            <div className="flex items-center justify-between text-xs text-uts-gris">
              <span className="flex items-center gap-1.5 font-medium text-uts-tinta">
                <FileCheck2 className="w-3.5 h-3.5 text-uts-verde-escudo" /> Criterios BDD
              </span>
              <span className="font-bold font-heading text-uts-tinta">
                {criteriosScore}
              </span>
            </div>
            <div className="w-full bg-uts-arena/60 rounded-full h-1.5 overflow-hidden">
              <div
                className="bg-uts-verde-escudo h-1.5 rounded-full transition-all duration-500"
                style={{ width: `${Math.min(100, criteriosScore)}%` }}
              />
            </div>
          </div>
        </div>
      </div>

      {/* Tarjeta de Análisis Cualitativo */}
      <div className="card p-6 bg-uts-blanco border-uts-arena space-y-4 shadow-uts-card">
        <div className="flex items-center gap-3">
          <div className="w-9 h-9 rounded-lg bg-uts-verde-escudo/10 border border-uts-verde-escudo/20 flex items-center justify-center text-uts-verde-escudo">
            <Bot className="w-5 h-5" />
          </div>
          <div>
            <h3 className="text-base font-bold font-heading text-uts-verde-oscuro">Diagnóstico Pedagógico de la IA</h3>
            <p className="text-xs text-uts-gris">
              Retroalimentación explicativa adaptada a los lineamientos metodológicos de las UTS
            </p>
          </div>
        </div>

        <div className="p-4 rounded-xl bg-uts-papel border border-uts-arena text-sm sm:text-base text-uts-tinta leading-relaxed whitespace-pre-line font-sans">
          {analisis_cualitativo}
        </div>
      </div>

      {/* Fortalezas vs Recomendaciones */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        {/* Fortalezas Detectadas */}
        <div className="card p-6 bg-uts-blanco border-uts-verde-escudo/30 space-y-4 shadow-uts-card">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <CheckCircle2 className="w-5 h-5 text-uts-verde-escudo" />
              <h4 className="text-sm font-bold font-heading text-uts-verde-oscuro uppercase tracking-wider">
                Fortalezas Detectadas
              </h4>
            </div>
            <span className="badge bg-limon text-uts-verde-oscuro text-xs border border-uts-verde-escudo/30 font-semibold">
              {fortalezas.length} aspectos positivos
            </span>
          </div>

          <div className="space-y-2.5">
            {fortalezas.length === 0 ? (
              <p className="text-xs text-uts-gris italic">No se identificaron fortalezas destacadas.</p>
            ) : (
              fortalezas.map((f, i) => (
                <div
                  key={i}
                  className="flex items-start gap-3 p-3 rounded-xl bg-uts-papel border border-uts-arena text-xs sm:text-sm text-uts-tinta"
                >
                  <span className="w-5 h-5 rounded-full bg-uts-verde-escudo/15 text-uts-verde-escudo font-bold flex items-center justify-center text-xs shrink-0 mt-0.5">
                    ✓
                  </span>
                  <span className="font-sans leading-relaxed">{f}</span>
                </div>
              ))
            )}
          </div>
        </div>

        {/* Recomendaciones de Mejora */}
        <div className="card p-6 bg-uts-blanco border-amber-500/30 space-y-4 shadow-uts-card">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <Lightbulb className="w-5 h-5 text-amber-400" />
              <h4 className="text-sm font-bold font-heading text-tinta uppercase tracking-wider">
                Recomendaciones Accionables
              </h4>
            </div>
            <span className="badge bg-amber-500/15 text-amber-300 text-xs border border-amber-500/30 font-semibold">
              {recomendaciones.length} sugerencias
            </span>
          </div>

          <div className="space-y-2.5">
            {recomendaciones.length === 0 ? (
              <p className="text-xs text-uts-gris italic">
                La historia no requiere recomendaciones adicionales. Cumple los criterios.
              </p>
            ) : (
              recomendaciones.map((r, i) => (
                <div
                  key={i}
                  className="flex items-start gap-3 p-3 rounded-xl bg-uts-papel border border-uts-arena text-xs sm:text-sm text-uts-tinta"
                >
                  <span className="w-5 h-5 rounded-full bg-amber-500/20 text-amber-400 font-bold flex items-center justify-center text-xs shrink-0 mt-0.5">
                    💡
                  </span>
                  <span className="font-sans leading-relaxed">{r}</span>
                </div>
              ))
            )}
          </div>
        </div>
      </div>
    </div>
  )
}
