import React, { useState } from 'react'
import { mensajeDeError } from '../api/client'
import { semanticApi } from '../api'
import { useAppStore } from '../store'
import type { SemanticSimilarityResult } from '../types'
import {
  GitCompare,
  Sparkles,
  RotateCcw,
  Loader2,
  AlertTriangle,
  Layers,
} from 'lucide-react'

// Presets para pruebas de similitud con 1 clic (Sprint 5)
const SEMANTIC_PRESETS = [
  {
    id: 'parafrasis_alta',
    title: '⚠️ Paráfrasis / Alta Redundancia (~88%)',
    tag: 'Redundante',
    textA: 'Como estudiante de las UTS, quiero consultar mis notas semestrales para verificar mi promedio acumulado.',
    textB: 'Como alumno de la UTS deseo ver las calificaciones del semestre para conocer mi promedio y estado académico.',
  },
  {
    id: 'mismo_dominio',
    title: '📘 Mismo Dominio / Afinidad Moderada (~65%)',
    tag: 'Moderada',
    textA: 'Como estudiante, quiero consultar mis notas semestrales para verificar mi promedio.',
    textB: 'Como estudiante, quiero descargar mi certificado de calificaciones en PDF para presentarlo en decanatura.',
  },
  {
    id: 'independientes',
    title: '✅ Historias Independientes (< 40%)',
    tag: 'Independiente',
    textA: 'Como estudiante, quiero descargar mi carné digital para ingresar al campus de las UTS.',
    textB: 'Como docente, quiero exportar las actas de notas para firmarlas antes del cierre de semestre.',
  },
  {
    id: 'identicas',
    title: '🚨 Duplicado Exacto (100%)',
    tag: 'Duplicado',
    textA: 'Como estudiante, quiero pagar mi matrícula en línea con PSE para asegurar mi cupo.',
    textB: 'Como estudiante, quiero pagar mi matrícula en línea con PSE para asegurar mi cupo.',
  },
]

export const SemanticComparator: React.FC = () => {
  const { addToast } = useAppStore()

  const [textA, setTextA] = useState(SEMANTIC_PRESETS[0].textA)
  const [textB, setTextB] = useState(SEMANTIC_PRESETS[0].textB)
  const [comparing, setComparing] = useState(false)
  const [result, setResult] = useState<SemanticSimilarityResult | null>(null)

  const handleSelectPreset = (preset: (typeof SEMANTIC_PRESETS)[0]) => {
    setTextA(preset.textA)
    setTextB(preset.textB)
    setResult(null)
  }

  const handleClear = () => {
    setTextA('')
    setTextB('')
    setResult(null)
  }

  const handleCompare = async () => {
    if (textA.trim().length < 5 || textB.trim().length < 5) {
      addToast('error', 'Ambas historias deben tener al menos 5 caracteres para ser comparadas.')
      return
    }

    setComparing(true)
    try {
      const data = await semanticApi.compareTwo(textA.trim(), textB.trim())
      setResult(data)
      addToast('success', `Similitud calculada: ${data.porcentaje.toFixed(1)}% (${data.clasificacion})`)
    } catch (err) {
      const msg = mensajeDeError(err, 'Error al comunicarse con el motor semántico.')
      addToast('error', msg)
    } finally {
      setComparing(false)
    }
  }

  const getCardStyle = (color?: string) => {
    switch (color) {
      case 'red':
        return {
          bg: 'bg-arcilla-fondo border-arcilla text-arcilla',
          badge: 'badge-critical',
          bar: 'bg-rose-500',
        }
      case 'yellow':
        return {
          bg: 'bg-ocre-fondo border-ocre text-ocre',
          badge: 'badge-mayor',
          bar: 'bg-amber-500',
        }
      case 'blue':
        return {
          bg: 'bg-uts-papel border-uts-arena text-uts-tinta',
          badge: 'bg-uts-blanco text-uts-verde-escudo border-uts-arena',
          bar: 'bg-uts-verde-escudo',
        }
      default:
        return {
          bg: 'bg-oliva-fondo border-oliva text-oliva',
          badge: 'badge-approved',
          bar: 'bg-accion',
        }
    }
  }

  const style = getCardStyle(result?.color)

  return (
    <div className="space-y-6 animate-fade-in">
      {/* Intro Hero UTS */}
      <div className="card p-6 bg-uts-blanco border-uts-arena space-y-4 shadow-uts-card">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
          <div>
            <div className="flex items-center gap-2 mb-1">
              <span className="badge bg-uts-papel text-uts-verde-escudo border border-uts-arena text-xs font-bold">
                <Sparkles className="w-3.5 h-3.5" /> Sentence Transformers · Multilingüe
              </span>
              <span className="uts-badge-acreditacion text-xs">Sprint 5</span>
            </div>
            <h2 className="text-xl font-bold font-heading text-uts-tinta flex items-center gap-2">
              <GitCompare className="w-5 h-5 text-uts-verde-escudo" />
              <span>Comparador Semántico & Detección de Duplicados</span>
            </h2>
            <p className="text-xs text-uts-gris mt-0.5 font-sans">
              Evalúa si dos historias abordan la misma funcionalidad mediante embeddings vectoriales y similitud de coseno · Unidades Tecnológicas de Santander
            </p>
          </div>
        </div>

        {/* Presets de prueba */}
        <div>
          <span className="text-[11px] font-bold text-uts-gris uppercase tracking-wider block mb-2 font-heading">
            Prueba rápida con 1 clic:
          </span>
          <div className="flex flex-wrap gap-2">
            {SEMANTIC_PRESETS.map((p) => (
              <button
                key={p.id}
                onClick={() => handleSelectPreset(p)}
                className="px-3 py-1.5 rounded-xl text-xs font-semibold bg-uts-papel hover:bg-uts-arena/50 border border-uts-arena text-uts-tinta transition-all active:scale-95 flex items-center gap-1.5 shadow-sm"
              >
                <span>{p.title}</span>
              </button>
            ))}
          </div>
        </div>
      </div>

      {/* Editor Lado a Lado */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        {/* Historia A */}
        <div className="card p-5 bg-uts-blanco border-uts-arena space-y-2 shadow-uts-card">
          <div className="flex items-center justify-between">
            <span className="text-xs font-bold text-uts-verde-escudo flex items-center gap-1.5 font-heading">
              <span className="w-5 h-5 rounded-md bg-uts-verde-escudo text-sobre-accion flex items-center justify-center text-[11px]">
                A
              </span>
              <span>Historia de Usuario 1</span>
            </span>
            <span className="text-[10px] text-uts-gris font-mono">{textA.length} caracteres</span>
          </div>
          <textarea
            rows={5}
            value={textA}
            onChange={(e) => setTextA(e.target.value)}
            placeholder="Como [rol], quiero [acción] para [beneficio]..."
            className="w-full bg-uts-papel border border-uts-arena rounded-xl text-xs sm:text-sm p-3.5 text-uts-tinta focus:outline-none focus:border-uts-verde-escudo focus:ring-1 focus:ring-uts-verde-escudo min-h-[120px] font-sans"
          />
        </div>

        {/* Historia B */}
        <div className="card p-5 bg-uts-blanco border-uts-arena space-y-2 shadow-uts-card">
          <div className="flex items-center justify-between">
            <span className="text-xs font-bold text-uts-morado flex items-center gap-1.5 font-heading">
              <span className="w-5 h-5 rounded-md bg-uts-morado text-tinta flex items-center justify-center text-[11px]">
                B
              </span>
              <span>Historia de Usuario 2</span>
            </span>
            <span className="text-[10px] text-uts-gris font-mono">{textB.length} caracteres</span>
          </div>
          <textarea
            rows={5}
            value={textB}
            onChange={(e) => setTextB(e.target.value)}
            placeholder="Como [rol], quiero [acción] para [beneficio]..."
            className="w-full bg-uts-papel border border-uts-arena rounded-xl text-xs sm:text-sm p-3.5 text-uts-tinta focus:outline-none focus:border-uts-verde-escudo focus:ring-1 focus:ring-uts-verde-escudo min-h-[120px] font-sans"
          />
        </div>
      </div>

      {/* Acciones */}
      <div className="flex items-center justify-between">
        <button
          type="button"
          onClick={handleClear}
          className="px-3.5 py-2 rounded-lg bg-uts-blanco hover:bg-uts-papel border border-uts-arena text-uts-gris hover:text-uts-tinta text-xs font-semibold flex items-center gap-1.5 transition-colors shadow-sm"
        >
          <RotateCcw className="w-3.5 h-3.5" />
          <span>Limpiar</span>
        </button>

        <button
          type="button"
          disabled={comparing || textA.trim().length < 5 || textB.trim().length < 5}
          onClick={handleCompare}
          className="btn-primary flex items-center gap-2 px-6 py-2.5 text-sm rounded-lg shadow-sm"
        >
          {comparing ? (
            <>
              <Loader2 className="w-4 h-4 animate-spin text-enlace" />
              <span>Calculando embeddings...</span>
            </>
          ) : (
            <>
              <GitCompare className="w-4 h-4" />
              <span>Calcular Similitud Semántica</span>
            </>
          )}
        </button>
      </div>

      {/* Resultados de Similitud */}
      {result && (
        <div className={`card p-6 sm:p-7 border shadow-xl space-y-6 ${style.bg} animate-fade-in`}>
          {/* Header del resultado */}
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b border-uts-arena pb-4">
            <div>
              <div className="flex items-center gap-2 mb-1">
                <span className={`badge border text-xs font-bold ${style.badge}`}>
                  {result.clasificacion.replace('_', ' ')}
                </span>
                <span className="badge bg-uts-blanco text-uts-gris border border-uts-arena text-xs">
                  Severidad: {result.nivel}
                </span>
                {result.es_duplicado && (
                  <span className="badge badge-critical text-xs flex items-center gap-1">
                    <AlertTriangle className="w-3 h-3" /> Posible Duplicado
                  </span>
                )}
              </div>
              <h3 className="text-xl font-bold font-heading text-uts-tinta">
                Diagnóstico de Similitud Semántica
              </h3>
            </div>

            {/* Puntuación grande */}
            <div className="text-right sm:border-l sm:border-uts-arena sm:pl-6">
              <div className="text-3xl sm:text-4xl font-black text-uts-tinta font-heading tracking-tight">
                {result.porcentaje.toFixed(1)}%
              </div>
              <span className="text-[10px] uppercase font-bold text-uts-gris block tracking-wider font-heading">
                Similitud Coseno
              </span>
            </div>
          </div>

          {/* Barra de progreso */}
          <div className="space-y-1.5">
            <div className="flex justify-between text-xs text-uts-gris font-medium font-sans">
              <span>0% (Independiente)</span>
              <span>55% (Afinidad)</span>
              <span>75% (Redundancia)</span>
              <span>100% (Idéntica)</span>
            </div>
            <div className="w-full h-3 rounded-full bg-uts-arena/50 overflow-hidden border border-uts-arena">
              <div
                className={`h-full rounded-full transition-all duration-700 ${style.bar}`}
                style={{ width: `${Math.min(100, Math.max(3, result.porcentaje))}%` }}
              />
            </div>
          </div>

          {/* Diagnóstico y Recomendación INVEST */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div className="p-4 rounded-xl bg-uts-blanco border border-uts-arena space-y-1.5 shadow-sm">
              <span className="text-[10px] font-bold uppercase tracking-wider text-uts-gris block font-heading">
                Diagnóstico INVEST:
              </span>
              <p className="text-xs sm:text-sm text-uts-tinta leading-relaxed font-sans">
                {result.diagnostico}
              </p>
            </div>

            <div className="p-4 rounded-xl bg-uts-blanco border border-uts-arena space-y-1.5 shadow-sm">
              <span className="text-[10px] font-bold uppercase tracking-wider text-uts-gris block font-heading">
                Recomendación para el Equipo:
              </span>
              <p className="text-xs sm:text-sm text-uts-tinta leading-relaxed font-sans">
                {result.recomendacion}
              </p>
            </div>
          </div>

          {/* Footer técnico */}
          <div className="flex items-center justify-between text-[11px] text-uts-gris pt-2 border-t border-uts-arena">
            <span className="flex items-center gap-1.5">
              <Layers className="w-3.5 h-3.5 text-uts-gris" />
              <span>Modelo de inferencia:</span>
              <code className="text-uts-verde-escudo font-mono text-[10px] bg-uts-papel px-2 py-0.5 rounded border border-uts-arena">
                {result.modelo_usado}
              </code>
            </span>

            <span className="font-medium">Criterio INVEST: Independent (I)</span>
          </div>
        </div>
      )}
    </div>
  )
}
