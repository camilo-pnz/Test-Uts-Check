import React, { useState, useEffect } from 'react'
import { mensajeDeError } from '../api/client'
import { createPortal } from 'react-dom'
import { reviewsApi } from '../api'
import { useAppStore } from '../store'
import type { Story, ExpertReview, ExpertReviewCreatePayload } from '../types'
import {
  X,
  GraduationCap,
  Award,
  Loader2,
  FileText,
  Sliders,
  Send,
} from 'lucide-react'

interface Props {
  isOpen: boolean
  onClose: () => void
  story: Story
  existingReview?: ExpertReview | null
  onReviewSaved: (savedReview: ExpertReview) => void
}

export const TeacherReviewModal: React.FC<Props> = ({
  isOpen,
  onClose,
  story,
  existingReview,
  onReviewSaved,
}) => {
  const { addToast } = useAppStore()

  // Form states
  const [scoreExperto, setScoreExperto] = useState<number>(existingReview?.score_experto ?? story.last_evaluation?.score_global ?? 80)
  const [bandaExperto, setBandaExperto] = useState<string>(existingReview?.banda_experto ?? 'Aprobada')
  const [comentarios, setComentarios] = useState<string>(existingReview?.comentarios ?? '')
  const [showDimensions, setShowDimensions] = useState<boolean>(false)
  const [dimensionScores, setDimensionScores] = useState({
    estructura: existingReview?.scores_dimensiones?.estructura ?? 80,
    claridad: existingReview?.scores_dimensiones?.claridad ?? 80,
    criterios_ac: existingReview?.scores_dimensiones?.criterios_ac ?? 80,
    atomicidad: existingReview?.scores_dimensiones?.atomicidad ?? 80,
    estimabilidad: existingReview?.scores_dimensiones?.estimabilidad ?? 80,
  })
  const [isSubmitting, setIsSubmitting] = useState(false)
  const [isLoadingReview, setIsLoadingReview] = useState(false)

  // Reset form when review or story changes, or fetch existing reviews from API
  useEffect(() => {
    let isMounted = true

    const loadReview = async () => {
      const activeReview = existingReview || story.latest_review
      if (activeReview) {
        setScoreExperto(activeReview.score_experto)
        setBandaExperto(activeReview.banda_experto)
        setComentarios(activeReview.comentarios || '')
        if (activeReview.scores_dimensiones) {
          setShowDimensions(true)
          setDimensionScores({
            estructura: activeReview.scores_dimensiones.estructura ?? 80,
            claridad: activeReview.scores_dimensiones.claridad ?? 80,
            criterios_ac: activeReview.scores_dimensiones.criterios_ac ?? 80,
            atomicidad: activeReview.scores_dimensiones.atomicidad ?? 80,
            estimabilidad: activeReview.scores_dimensiones.estimabilidad ?? 80,
          })
        }
      } else if (story?.id) {
        setIsLoadingReview(true)
        try {
          const revs = await reviewsApi.getStoryReviews(story.id)
          if (isMounted && revs && revs.length > 0) {
            const latest = revs[0]
            setScoreExperto(latest.score_experto)
            setBandaExperto(latest.banda_experto)
            setComentarios(latest.comentarios || '')
            if (latest.scores_dimensiones) {
              setShowDimensions(true)
              setDimensionScores({
                estructura: latest.scores_dimensiones.estructura ?? 80,
                claridad: latest.scores_dimensiones.claridad ?? 80,
                criterios_ac: latest.scores_dimensiones.criterios_ac ?? 80,
                atomicidad: latest.scores_dimensiones.atomicidad ?? 80,
                estimabilidad: latest.scores_dimensiones.estimabilidad ?? 80,
              })
            }
            return
          }
        } catch {
          // Si no hay reviews, se usan los defaults
        } finally {
          if (isMounted) setIsLoadingReview(false)
        }

        const baseScore = story.last_evaluation?.score_global ?? 80
        setScoreExperto(Math.round(baseScore))
        if (baseScore >= 80) setBandaExperto('Aprobada')
        else if (baseScore >= 60) setBandaExperto('Requiere revisión')
        else setBandaExperto('Rechazada')
        setComentarios('')
      }
    }

    if (isOpen) {
      loadReview()
    }

    return () => {
      isMounted = false
    }
  }, [existingReview, story, isOpen])

  // Escuchar tecla escape
  useEffect(() => {
    if (!isOpen) return
    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Escape') onClose()
    }
    window.addEventListener('keydown', handleKeyDown)
    return () => window.removeEventListener('keydown', handleKeyDown)
  }, [isOpen, onClose])

  // Bloquear scroll
  useEffect(() => {
    if (isOpen) {
      document.body.style.overflow = 'hidden'
    } else {
      document.body.style.overflow = ''
    }
    return () => {
      document.body.style.overflow = ''
    }
  }, [isOpen])

  if (!isOpen) return null

  // Sincronizar banda sugerida cuando cambia score
  const handleScoreChange = (newScore: number) => {
    setScoreExperto(newScore)
    if (newScore >= 80) setBandaExperto('Aprobada')
    else if (newScore >= 60) setBandaExperto('Requiere revisión')
    else setBandaExperto('Rechazada')
  }

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setIsSubmitting(true)
    try {
      const payload: ExpertReviewCreatePayload = {
        score_experto: Number(scoreExperto),
        banda_experto: bandaExperto,
        comentarios: comentarios.trim() ? comentarios.trim() : null,
        scores_dimensiones: showDimensions ? dimensionScores : undefined,
      }
      const saved = await reviewsApi.createOrUpdateReview(story.id, payload)
      addToast('success', 'Valoración docente guardada exitosamente.')
      onReviewSaved(saved)
      onClose()
    } catch (err) {
      const msg = mensajeDeError(err, 'Error al guardar valoración docente.')
      addToast('error', msg)
    } finally {
      setIsSubmitting(false)
    }
  }

  return createPortal(
    <div
      className="legacy-dark dark fixed inset-0 z-[120] bg-velo backdrop-blur-sm overflow-y-auto animate-fade-in flex items-center justify-center p-3 sm:p-6"
      onClick={(e) => {
        if (e.target === e.currentTarget) onClose()
      }}
    >
      <div className="bg-hoja border border-linea rounded-2xl w-full max-w-3xl shadow-2xl overflow-hidden flex flex-col max-h-[90vh]">
        {/* Cabecera Institucional UTS */}
        <div className="p-5 border-b border-linea flex items-center justify-between bg-papel text-tinta">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-xl bg-oliva-fondo border border-oliva flex items-center justify-center text-oliva shadow-sm">
              <GraduationCap className="w-5 h-5 text-oliva" />
            </div>
            <div>
              <h2 className="text-lg font-bold font-heading text-tinta flex items-center gap-2">
                <span>Valoración Experta del Docente</span>
                <span className="uts-badge-acreditacion text-[11px]">
                  Sprint 6
                </span>
                {isLoadingReview && (
                  <span className="text-[11px] text-oliva flex items-center gap-1 font-normal font-sans">
                    <Loader2 className="w-3 h-3 animate-spin" /> Cargando valoración previa...
                  </span>
                )}
              </h2>
              <p className="text-xs text-tinta-suave font-sans">
                Calificación formativa de calidad e INVEST para el estudiante · Unidades Tecnológicas de Santander
              </p>
            </div>
          </div>
          <button
            onClick={onClose}
            className="p-2 text-tinta-suave hover:text-tinta rounded-lg hover:bg-linea transition-colors"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Contenido scrolleable */}
        <div className="p-6 overflow-y-auto space-y-6 flex-1 custom-scrollbar bg-uts-blanco text-uts-tinta">
          {/* Ficha de la Historia */}
          <div className="p-4 rounded-xl bg-uts-papel border border-uts-arena space-y-3">
            <div className="flex items-center justify-between">
              <span className="text-xs font-bold text-uts-verde-escudo font-mono">
                HU #{story.id} · v{story.version}
              </span>
              <span className="badge bg-uts-blanco text-uts-gris border border-uts-arena text-[11px]">
                {story.status}
              </span>
            </div>
            <h3 className="text-sm font-bold text-uts-tinta font-heading">{story.title}</h3>
            <p className="text-xs text-uts-tinta bg-uts-blanco p-3 rounded-lg border border-uts-arena leading-relaxed font-mono">
              {story.text}
            </p>

            {story.acceptance_criteria && story.acceptance_criteria.length > 0 && (
              <div className="space-y-1 pt-1">
                <span className="text-[11px] font-bold text-uts-gris uppercase tracking-wider block">
                  Criterios de Aceptación ({story.acceptance_criteria.length}):
                </span>
                <ul className="space-y-1 text-xs text-uts-tinta pl-4 list-disc">
                  {story.acceptance_criteria.map((ca, idx) => (
                    <li key={ca.id || idx} className="leading-relaxed">
                      {ca.description}
                    </li>
                  ))}
                </ul>
              </div>
            )}
          </div>

          {/* Formulario de Evaluación */}
          <form onSubmit={handleSubmit} className="space-y-6">
            {/* Calificación Numérica y Banda */}
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4 p-4 rounded-xl bg-uts-papel border border-uts-arena">
              {/* Slider de Calificación */}
              <div className="space-y-2">
                <div className="flex items-center justify-between">
                  <label className="text-xs font-bold text-uts-tinta flex items-center gap-1.5 font-heading">
                    <Award className="w-4 h-4 text-uts-verde-escudo" />
                    Puntuación Cuantitativa:
                  </label>
                  <span className="text-lg font-black text-uts-verde-escudo font-heading">
                    {scoreExperto} / 100
                  </span>
                </div>
                <input
                  type="range"
                  min="0"
                  max="100"
                  step="1"
                  value={scoreExperto}
                  onChange={(e) => handleScoreChange(Number(e.target.value))}
                  className="w-full h-2 bg-uts-arena rounded-lg appearance-none cursor-pointer accent-uts-verde-escudo"
                />
                <div className="flex justify-between gap-1 text-[10px]">
                  <button
                    type="button"
                    onClick={() => handleScoreChange(90)}
                    className="px-2 py-0.5 rounded bg-oliva-fondo text-oliva border border-oliva hover:bg-[#1D3B24] font-semibold"
                  >
                    90 (Aprobada)
                  </button>
                  <button
                    type="button"
                    onClick={() => handleScoreChange(70)}
                    className="px-2 py-0.5 rounded bg-ocre-fondo text-ocre border border-ocre hover:bg-[#3D2E1A] font-semibold"
                  >
                    70 (Revisión)
                  </button>
                  <button
                    type="button"
                    onClick={() => handleScoreChange(50)}
                    className="px-2 py-0.5 rounded bg-arcilla-fondo text-arcilla border border-arcilla hover:bg-[#421E1E] font-semibold"
                  >
                    50 (Rechazada)
                  </button>
                </div>
              </div>

              {/* Banda de Evaluación Docente */}
              <div className="space-y-2">
                <label className="text-xs font-bold text-uts-tinta block font-heading">
                  Banda Dictaminada por el Docente:
                </label>
                <div className="grid grid-cols-3 gap-2">
                  <button
                    type="button"
                    onClick={() => setBandaExperto('Aprobada')}
                    className={`p-2.5 rounded-xl text-xs font-bold border transition-all flex flex-col items-center gap-1 ${
                      bandaExperto === 'Aprobada'
                        ? 'bg-oliva-fondo border-uts-verde-escudo text-oliva shadow-sm font-heading ring-2 ring-uts-verde-escudo/30'
                        : 'bg-uts-blanco border-uts-arena text-uts-gris hover:bg-uts-papel'
                    }`}
                  >
                    <span>✅</span>
                    <span>Aprobada</span>
                  </button>

                  <button
                    type="button"
                    onClick={() => setBandaExperto('Requiere revisión')}
                    className={`p-2.5 rounded-xl text-xs font-bold border transition-all flex flex-col items-center gap-1 ${
                      bandaExperto.includes('revis') || bandaExperto.includes('Revis')
                        ? 'bg-ocre-fondo border-amber-500 text-ocre shadow-sm font-heading ring-2 ring-amber-500/30'
                        : 'bg-uts-blanco border-uts-arena text-uts-gris hover:bg-uts-papel'
                    }`}
                  >
                    <span>🔶</span>
                    <span>Revisión</span>
                  </button>

                  <button
                    type="button"
                    onClick={() => setBandaExperto('Rechazada')}
                    className={`p-2.5 rounded-xl text-xs font-bold border transition-all flex flex-col items-center gap-1 ${
                      bandaExperto === 'Rechazada'
                        ? 'bg-arcilla-fondo border-rose-500 text-arcilla shadow-sm font-heading ring-2 ring-rose-500/30'
                        : 'bg-uts-blanco border-uts-arena text-uts-gris hover:bg-uts-papel'
                    }`}
                  >
                    <span>❌</span>
                    <span>Rechazada</span>
                  </button>
                </div>
              </div>
            </div>

            {/* Toggle Calificación por Dimensiones */}
            <div className="space-y-3">
              <button
                type="button"
                onClick={() => setShowDimensions(!showDimensions)}
                className="text-xs text-uts-verde-escudo hover:text-uts-verde-oscuro flex items-center gap-1.5 font-bold"
              >
                <Sliders className="w-3.5 h-3.5" />
                {showDimensions
                  ? 'Ocultar desglose por dimensiones INVEST'
                  : 'Desglosar evaluación manual por dimensiones (Opcional)'}
              </button>

              {showDimensions && (
                <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3 p-4 rounded-xl bg-uts-papel border border-uts-arena animate-fade-in">
                  <div>
                    <label className="text-[11px] text-uts-tinta font-semibold block mb-1">
                      Estructura Canónica: {dimensionScores.estructura} pts
                    </label>
                    <input
                      type="range"
                      min="0"
                      max="100"
                      value={dimensionScores.estructura}
                      onChange={(e) =>
                        setDimensionScores({ ...dimensionScores, estructura: Number(e.target.value) })
                      }
                      className="w-full h-1.5 bg-uts-arena rounded accent-uts-verde-escudo"
                    />
                  </div>

                  <div>
                    <label className="text-[11px] text-uts-tinta font-semibold block mb-1">
                      Claridad y Precisión: {dimensionScores.claridad} pts
                    </label>
                    <input
                      type="range"
                      min="0"
                      max="100"
                      value={dimensionScores.claridad}
                      onChange={(e) =>
                        setDimensionScores({ ...dimensionScores, claridad: Number(e.target.value) })
                      }
                      className="w-full h-1.5 bg-uts-arena rounded accent-uts-verde-escudo"
                    />
                  </div>

                  <div>
                    <label className="text-[11px] text-uts-tinta font-semibold block mb-1">
                      Criterios BDD: {dimensionScores.criterios_ac} pts
                    </label>
                    <input
                      type="range"
                      min="0"
                      max="100"
                      value={dimensionScores.criterios_ac}
                      onChange={(e) =>
                        setDimensionScores({ ...dimensionScores, criterios_ac: Number(e.target.value) })
                      }
                      className="w-full h-1.5 bg-uts-arena rounded accent-uts-verde-escudo"
                    />
                  </div>

                  <div>
                    <label className="text-[11px] text-uts-tinta font-semibold block mb-1">
                      Atomicidad: {dimensionScores.atomicidad} pts
                    </label>
                    <input
                      type="range"
                      min="0"
                      max="100"
                      value={dimensionScores.atomicidad}
                      onChange={(e) =>
                        setDimensionScores({ ...dimensionScores, atomicidad: Number(e.target.value) })
                      }
                      className="w-full h-1.5 bg-uts-arena rounded accent-uts-verde-escudo"
                    />
                  </div>

                  <div>
                    <label className="text-[11px] text-uts-tinta font-semibold block mb-1">
                      Estimabilidad: {dimensionScores.estimabilidad} pts
                    </label>
                    <input
                      type="range"
                      min="0"
                      max="100"
                      value={dimensionScores.estimabilidad}
                      onChange={(e) =>
                        setDimensionScores({ ...dimensionScores, estimabilidad: Number(e.target.value) })
                      }
                      className="w-full h-1.5 bg-uts-arena rounded accent-uts-verde-escudo"
                    />
                  </div>
                </div>
              )}
            </div>

            {/* Retroalimentación Pedagógica Docente */}
            <div className="space-y-1.5">
              <label className="text-xs font-bold text-uts-tinta flex items-center gap-1.5 font-heading">
                <FileText className="w-3.5 h-3.5 text-uts-verde-escudo" />
                Retroalimentación Cualitativa / Observaciones del Docente:
              </label>
              <textarea
                value={comentarios}
                onChange={(e) => setComentarios(e.target.value)}
                rows={4}
                placeholder="Escribe recomendaciones pedagógicas para el estudiante (p. ej. 'Redefinir el criterio de aceptación número 2 usando la precondición Dado que...')"
                className="w-full px-3.5 py-2.5 bg-uts-blanco border border-uts-arena rounded-xl text-xs text-uts-tinta placeholder-uts-gris focus:outline-none focus:border-uts-verde-escudo focus:ring-1 focus:ring-uts-verde-escudo transition-colors font-sans"
              />
            </div>

            {/* Acciones del Modal */}
            <div className="flex items-center justify-end gap-3 pt-4 border-t border-uts-arena">
              <button
                type="button"
                onClick={onClose}
                disabled={isSubmitting}
                className="px-4 py-2 rounded-xl text-xs font-medium text-uts-gris hover:text-uts-tinta hover:bg-uts-arena/40 transition-colors"
              >
                Cancelar
              </button>
              <button
                type="submit"
                disabled={isSubmitting}
                className="btn-primary text-xs flex items-center gap-2 px-5 py-2.5 rounded-lg shadow-sm"
              >
                {isSubmitting ? (
                  <>
                    <Loader2 className="w-4 h-4 animate-spin" />
                    Guardando Valoración...
                  </>
                ) : (
                  <>
                    <Send className="w-4 h-4" />
                    Guardar Valoración Docente
                  </>
                )}
              </button>
            </div>
          </form>
        </div>
      </div>
    </div>,
    document.body
  )
}
