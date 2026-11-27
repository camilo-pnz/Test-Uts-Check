import React, { useState } from 'react'
import type { EvaluationResult, EvaluateStoryWithAIResponse } from '../types'
import { EvaluationDashboard } from './EvaluationDashboard'
import { AIEvaluationView } from './AIEvaluationView'
import {
  GitCompare,
  Sparkles,
  Bot,
  Scale,
  CheckCircle2,
  AlertTriangle,
  Bookmark,
} from 'lucide-react'

interface HybridEvaluationViewProps {
  nlpResult: EvaluationResult
  aiResult: EvaluateStoryWithAIResponse
  storyText: string
  criteria?: string[]
  showSaveButton?: boolean
  onSaveToProject?: () => void
  onApplySuggestion?: (suggestedText: string, tipo: string) => void
}

export const HybridEvaluationView: React.FC<HybridEvaluationViewProps> = ({
  nlpResult,
  aiResult,
  storyText,
  criteria,
  showSaveButton = true,
  onSaveToProject,
  onApplySuggestion,
}) => {
  const [activeSubTab, setActiveSubTab] = useState<'consensus' | 'nlp_detail' | 'ai_detail'>(
    'consensus'
  )

  const nlpScore = nlpResult.score_global
  const aiScore = aiResult.score_global
  const consensusScore = (nlpScore + aiScore) / 2
  const delta = Math.abs(nlpScore - aiScore)

  const getConsensusDetails = () => {
    if (delta <= 10) {
      return {
        level: 'ALTO',
        label: 'Consenso Fuerte',
        badgeClass: 'bg-limon text-uts-verde-oscuro border-uts-verde-escudo/30',
        icon: <CheckCircle2 className="w-4 h-4 text-uts-verde-escudo" />,
        desc: 'Ambos motores coinciden sólidamente. Las reglas sintácticas y el análisis de la IA respaldan la misma conclusión.',
      }
    }
    if (delta <= 25) {
      return {
        level: 'MODERADO',
        label: 'Consenso Moderado',
        badgeClass: 'bg-amber-500/15 text-amber-300 border-amber-500/30',
        icon: <Scale className="w-4 h-4 text-amber-400" />,
        desc: 'Existe acuerdo general con ligeras discrepancias en ponderación morfosintáctica vs semántica de la IA.',
      }
    }
    return {
      level: 'DISCREPANCIA',
      label: 'Discrepancia Notoria',
      badgeClass: 'bg-rose-500/15 text-rose-300 border-rose-500/30',
      icon: <AlertTriangle className="w-4 h-4 text-rose-400" />,
      desc: 'Divergencia significativa (Δ > 25 pts). Se sugiere revisión en el Panel Docente para arbitraje humano.',
    }
  }

  const consensus = getConsensusDetails()

  // Mapeo comparativo de dimensiones
  const comparisonDimensions = [
    {
      name: 'Estructura Canónica',
      key: 'estructura',
      nlp: nlpResult.scores_dimensiones.estructura,
      ai: aiResult.scores_dimensiones.estructura ?? 0,
    },
    {
      name: 'Claridad & Vocabulario',
      key: 'claridad',
      nlp: nlpResult.scores_dimensiones.claridad,
      ai: aiResult.scores_dimensiones.claridad ?? 0,
    },
    {
      name: 'Atomicidad & Alcance',
      key: 'atomicidad',
      nlp: nlpResult.scores_dimensiones.atomicidad,
      ai: aiResult.scores_dimensiones.atomicidad ?? 0,
    },
    {
      name: 'Estimabilidad Técnica',
      key: 'estimabilidad',
      nlp: nlpResult.scores_dimensiones.estimabilidad,
      ai: aiResult.scores_dimensiones.estimabilidad ?? 0,
    },
    {
      name: 'Criterios de Aceptación',
      key: 'criterios_ac',
      nlp: nlpResult.scores_dimensiones.criterios_ac,
      ai: aiResult.scores_dimensiones.criterios_ac ?? aiResult.scores_dimensiones.criterios ?? 0,
    },
  ]

  return (
    <div className="space-y-6 animate-fade-in">
      {/* Selector de Pestaña de Inspección Híbrida */}
      <div className="flex flex-wrap items-center justify-between gap-4 p-2 rounded-2xl bg-uts-blanco border border-uts-arena shadow-sm">
        <div className="flex items-center gap-1">
          <button
            type="button"
            onClick={() => setActiveSubTab('consensus')}
            className={`flex items-center gap-2 px-4 py-2 rounded-xl text-xs sm:text-sm font-semibold font-heading transition-all ${
              activeSubTab === 'consensus'
                ? 'bg-uts-verde-escudo text-sobre-accion shadow-sm'
                : 'text-uts-gris hover:text-uts-verde-oscuro hover:bg-uts-papel'
            }`}
          >
            <GitCompare className="w-4 h-4 text-enlace" />
            <span>Resumen de Consenso</span>
          </button>

          <button
            type="button"
            onClick={() => setActiveSubTab('nlp_detail')}
            className={`flex items-center gap-2 px-4 py-2 rounded-xl text-xs sm:text-sm font-semibold font-heading transition-all ${
              activeSubTab === 'nlp_detail'
                ? 'bg-blue-700 text-white shadow-sm'
                : 'text-uts-gris hover:text-blue-700 hover:bg-uts-papel'
            }`}
          >
            <Sparkles className="w-4 h-4 text-blue-300" />
            <span>Detalle PNL (spaCy)</span>
          </button>

          <button
            type="button"
            onClick={() => setActiveSubTab('ai_detail')}
            className={`flex items-center gap-2 px-4 py-2 rounded-xl text-xs sm:text-sm font-semibold font-heading transition-all ${
              activeSubTab === 'ai_detail'
                ? 'bg-uts-morado text-tinta shadow-sm'
                : 'text-uts-gris hover:text-uts-morado hover:bg-uts-papel'
            }`}
          >
            <Bot className="w-4 h-4 text-purple-200" />
            <span>Detalle IA (Gemini)</span>
          </button>
        </div>

        {showSaveButton && onSaveToProject && (
          <button
            type="button"
            onClick={onSaveToProject}
            className="btn-primary text-xs px-3.5 py-2 flex items-center gap-1.5"
          >
            <Bookmark className="w-3.5 h-3.5 text-enlace" />
            <span>Guardar en Proyecto</span>
          </button>
        )}
      </div>

      {activeSubTab === 'consensus' && (
        <div className="space-y-6">
          {/* Header Comparativo: PNL vs IA vs Promedio */}
          <div className="card p-6 sm:p-8 bg-uts-blanco border-uts-arena shadow-uts-card relative overflow-hidden">
            <div className="grid grid-cols-1 md:grid-cols-3 gap-6 items-center">
              {/* Tarjeta PNL */}
              <div className="p-5 rounded-2xl bg-[#0E1B2E] border border-linea-fuerte flex flex-col items-center text-center space-y-2">
                <span className="badge bg-hueco text-tinta text-xs border border-linea-fuerte flex items-center gap-1 font-semibold">
                  <Sparkles className="w-3 h-3 text-tinta" /> Reglas PNL (spaCy)
                </span>
                <span className="text-4xl sm:text-5xl font-black font-heading text-tinta">
                  {nlpScore.toFixed(0)}
                  <span className="text-sm font-normal text-uts-gris">/100</span>
                </span>
                <div className="text-xs text-uts-gris font-medium">
                  Banda: <span className="font-bold text-uts-tinta">{nlpResult.banda}</span>
                </div>
                <p className="text-[11px] text-uts-gris">
                  {nlpResult.hallazgos.length} deducciones sintácticas por rúbrica
                </p>
              </div>

              {/* Centro: Indicador de Consenso */}
              <div className="flex flex-col items-center text-center space-y-3">
                <div
                  className={`px-3 py-1.5 rounded-full text-xs font-bold border flex items-center gap-1.5 ${consensus.badgeClass}`}
                >
                  {consensus.icon}
                  <span>{consensus.label}</span>
                </div>

                <div>
                  <span className="text-xs text-uts-gris uppercase font-heading font-bold tracking-wider block">
                    Score Consensuado
                  </span>
                  <span className="text-3xl font-extrabold font-heading text-tinta">
                    {consensusScore.toFixed(1)}
                  </span>
                </div>

                <div className="text-xs text-uts-gris bg-uts-papel px-3 py-1 rounded-full border border-uts-arena">
                  Discrepancia Δ = <span className="font-mono text-uts-verde-escudo font-bold">{delta.toFixed(1)} pts</span>
                </div>

                <p className="text-[11px] text-uts-gris max-w-xs font-sans">{consensus.desc}</p>
              </div>

              {/* Tarjeta IA */}
              <div className="p-5 rounded-2xl bg-[#1A1230] border border-[#3B2A6B] flex flex-col items-center text-center space-y-2">
                <span className="badge bg-uts-morado/15 text-uts-morado text-xs border border-uts-morado/30 flex items-center gap-1 font-semibold">
                  <Bot className="w-3 h-3 text-uts-morado" /> IA Generativa (Gemini)
                </span>
                <span className="text-4xl sm:text-5xl font-black font-heading text-tinta">
                  {aiScore.toFixed(0)}
                  <span className="text-sm font-normal text-uts-gris">/100</span>
                </span>
                <div className="text-xs text-uts-gris font-medium">
                  Banda: <span className="font-bold text-uts-tinta">{aiResult.banda}</span>
                </div>
                <p className="text-[11px] text-uts-gris">
                  {aiResult.proveedor_usado} ({aiResult.latencia_ms} ms)
                </p>
              </div>
            </div>
          </div>

          {/* Matriz Comparativa de Dimensiones */}
          <div className="card p-6 bg-uts-blanco border-uts-arena space-y-4 shadow-uts-card">
            <div className="flex items-center justify-between">
              <div>
                <h3 className="text-base font-bold font-heading text-tinta">Comparativa de Dimensiones INVEST</h3>
                <p className="text-xs text-uts-gris">
                  Contraste directo entre deducciones determinísticas (PNL) y comprensión contextual (IA)
                </p>
              </div>
              <div className="flex items-center gap-3 text-xs">
                <span className="flex items-center gap-1.5 text-blue-400 font-semibold">
                  <span className="w-2.5 h-2.5 rounded-full bg-blue-500 inline-block" /> PNL
                </span>
                <span className="flex items-center gap-1.5 text-uts-morado font-semibold">
                  <span className="w-2.5 h-2.5 rounded-full bg-uts-morado inline-block" /> IA
                </span>
              </div>
            </div>

            <div className="space-y-4 pt-2">
              {comparisonDimensions.map((dim) => {
                const dimDelta = Math.abs(dim.nlp - dim.ai)
                return (
                  <div key={dim.key} className="p-3.5 rounded-xl bg-uts-papel border border-uts-arena space-y-2">
                    <div className="flex items-center justify-between text-xs sm:text-sm">
                      <span className="font-medium font-heading text-uts-tinta">{dim.name}</span>
                      <div className="flex items-center gap-4">
                        <span className="text-blue-400 font-bold font-mono">PNL: {dim.nlp} pts</span>
                        <span className="text-uts-morado font-bold font-mono">IA: {dim.ai} pts</span>
                        <span className="text-[11px] text-uts-gris font-mono">Δ {dimDelta.toFixed(0)}</span>
                      </div>
                    </div>

                    <div className="grid grid-cols-2 gap-2">
                      <div className="w-full bg-uts-arena/50 rounded-full h-2 overflow-hidden">
                        <div
                          className="bg-blue-500 h-2 rounded-full transition-all duration-500"
                          style={{ width: `${Math.min(100, dim.nlp)}%` }}
                        />
                      </div>
                      <div className="w-full bg-uts-arena/50 rounded-full h-2 overflow-hidden">
                        <div
                          className="bg-uts-morado h-2 rounded-full transition-all duration-500"
                          style={{ width: `${Math.min(100, dim.ai)}%` }}
                        />
                      </div>
                    </div>
                  </div>
                )
              })}
            </div>
          </div>

          {/* Sintesis Cruzada: Hallazgos PNL vs Fortalezas/Recomendaciones IA */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            {/* Resumen PNL */}
            <div className="card p-6 bg-uts-blanco border-linea-fuerte space-y-3 shadow-uts-card">
              <div className="flex items-center justify-between">
                <span className="text-sm font-bold font-heading text-tinta flex items-center gap-1.5">
                  <Sparkles className="w-4 h-4 text-tinta" /> Hallazgos Clave de spaCy
                </span>
                <span className="badge bg-hueco text-tinta text-xs border border-linea-fuerte font-semibold">
                  {nlpResult.hallazgos.length} reglas
                </span>
              </div>
              <div className="space-y-2 max-h-64 overflow-y-auto pr-1">
                {nlpResult.hallazgos.length === 0 ? (
                  <p className="text-xs text-uts-gris italic">No se detectaron penalizaciones sintácticas.</p>
                ) : (
                  nlpResult.hallazgos.slice(0, 4).map((h, i) => (
                    <div
                      key={i}
                      className="p-2.5 rounded-lg bg-uts-papel border border-uts-arena text-xs text-uts-tinta space-y-1"
                    >
                      <div className="flex items-center justify-between">
                        <span className="font-mono text-blue-400 font-bold">{h.id_regla}</span>
                        <span className="text-amber-400 text-[10px] font-bold px-1.5 py-0.5 rounded bg-amber-500/15 border border-amber-500/25">
                          {h.severidad}
                        </span>
                      </div>
                      <p className="text-uts-gris">{h.mensaje}</p>
                    </div>
                  ))
                )}
              </div>
            </div>

            {/* Resumen IA */}
            <div className="card p-6 bg-uts-blanco border-uts-morado/30 space-y-3 shadow-uts-card">
              <div className="flex items-center justify-between">
                <span className="text-sm font-bold font-heading text-uts-morado flex items-center gap-1.5">
                  <Bot className="w-4 h-4 text-uts-morado" /> Diagnóstico Cualitativo de Gemini
                </span>
                <span className="badge bg-uts-morado/10 text-uts-morado text-xs border border-uts-morado/25 font-semibold">
                  Tutor IA
                </span>
              </div>
              <div className="p-3 rounded-lg bg-uts-papel border border-uts-arena text-xs text-uts-tinta leading-relaxed max-h-64 overflow-y-auto font-sans">
                {aiResult.analisis_cualitativo}
              </div>
            </div>
          </div>
        </div>
      )}

      {activeSubTab === 'nlp_detail' && (
        <EvaluationDashboard
          result={nlpResult}
          showSaveButton={true}
          onSaveToProject={onSaveToProject}
          onApplySuggestion={onApplySuggestion}
        />
      )}

      {activeSubTab === 'ai_detail' && (
        <AIEvaluationView
          result={aiResult}
          storyText={storyText}
          criteria={criteria}
          onSaveToProject={onSaveToProject}
          showSaveButton={true}
        />
      )}
    </div>
  )
}
