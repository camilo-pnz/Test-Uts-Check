import React, { useState, useEffect } from 'react'
import { mensajeDeError } from '../api/client'
import { useExigirSesion } from '../hooks/useExigirSesion'
import {
  Sparkles,
  Bot,
  CheckCircle2,
  Copy,
  Check,
  ShieldCheck,
  Zap,
  BookOpen,
  ArrowRight,
  X,
  RefreshCw,
  Cpu,
  AlertTriangle,
  Plus,
  Trash2,
} from 'lucide-react'
import { useAppStore } from '../store'
import { assistantApi } from '../api'
import type {
  AssistantStatus,
  ImproveStoryResponse,
  GenerateCriteriaResponse,
  ExplainRuleResponse,
} from '../types'

interface AIAssistantModalProps {
  initialStoryText?: string
  onApplyImprovedStory?: (improvedText: string, suggestedCriteria?: string[]) => void
}

export const AIAssistantModal: React.FC<AIAssistantModalProps> = ({
  initialStoryText = '',
  onApplyImprovedStory,
}) => {
  const {
    isAIAssistantModalOpen,
    closeAIAssistantModal,
    aiAssistantInitialText,
    aiAssistantInitialCriteria,
    addToast,
  } = useAppStore()
  const exigirSesion = useExigirSesion()

  const [storyInput, setStoryInput] = useState(aiAssistantInitialText || initialStoryText || '')
  const [criteriaInput, setCriteriaInput] = useState<string[]>(aiAssistantInitialCriteria || [])
  const [activeTab, setActiveTab] = useState<'improve' | 'criteria' | 'explain'>('improve')
  const [status, setStatus] = useState<AssistantStatus | null>(null)
  const [isLoadingStatus, setIsLoadingStatus] = useState(false)

  // Estados de acciones
  const [isProcessing, setIsProcessing] = useState(false)
  const [improvedResult, setImprovedResult] = useState<ImproveStoryResponse | null>(null)
  const [criteriaResult, setCriteriaResult] = useState<GenerateCriteriaResponse | null>(null)
  const [explainResult, setExplainResult] = useState<ExplainRuleResponse | null>(null)

  // Selector de reglas
  const [selectedRule, setSelectedRule] = useState('E004')
  const [copiedField, setCopiedField] = useState<string | null>(null)

  useEffect(() => {
    if (isAIAssistantModalOpen) {
      if (aiAssistantInitialText) {
        setStoryInput(aiAssistantInitialText)
      } else if (initialStoryText) {
        setStoryInput(initialStoryText)
      }
      setCriteriaInput(aiAssistantInitialCriteria || [])
      fetchStatus()
    }
  }, [isAIAssistantModalOpen, aiAssistantInitialText, aiAssistantInitialCriteria, initialStoryText])

  const fetchStatus = async () => {
    setIsLoadingStatus(true)
    try {
      const data = await assistantApi.getStatus()
      setStatus(data)
    } catch (err) {
      console.warn('No se pudo obtener el estado del asistente:', err)
    } finally {
      setIsLoadingStatus(false)
    }
  }

  const handleImprove = async () => {
    if (!storyInput.trim() || storyInput.trim().length < 5) {
      addToast('error', 'Por favor ingresa un texto de historia válido (mínimo 5 caracteres).')
      return
    }
    if (!exigirSesion('Inicia sesión para usar el asistente de IA.')) return

    setIsProcessing(true)
    setImprovedResult(null)
    try {
      const validCriteria = criteriaInput.filter((c) => c.trim().length > 0)
      const res = await assistantApi.improveStory({
        text: storyInput,
        criteria: validCriteria.length > 0 ? validCriteria : undefined,
      })
      setImprovedResult(res)
      if (res.historia_reescrita && res.es_valida !== false) {
        addToast('success', `Historia reescrita exitosamente vía ${res.proveedor_usado}`)
      } else {
        addToast('error', res.explicacion_cambios?.[0] || 'Texto no válido: contiene caracteres aleatorios.')
      }
    } catch (err) {
      addToast('error', mensajeDeError(err, 'Error al reescribir la historia.'))
    } finally {
      setIsProcessing(false)
    }
  }

  const handleGenerateCriteria = async () => {
    if (!storyInput.trim() || storyInput.trim().length < 5) {
      addToast('error', 'Por favor ingresa una historia para generar sus criterios BDD.')
      return
    }
    if (!exigirSesion('Inicia sesión para usar el asistente de IA.')) return

    setIsProcessing(true)
    setCriteriaResult(null)
    try {
      const res = await assistantApi.generateCriteria({ text: storyInput, count: 3 })
      setCriteriaResult(res)
      if (res.total > 0 && !res.criterios?.[0]?.startsWith('⚠️')) {
        addToast('success', `Criterios Gherkin sintetizados vía ${res.proveedor_usado}`)
      } else {
        addToast('error', res.criterios?.[0] || 'No se pudieron generar criterios para este texto.')
      }
    } catch (err) {
      addToast('error', mensajeDeError(err, 'Error al generar criterios BDD.'))
    } finally {
      setIsProcessing(false)
    }
  }

  const handleExplainRule = async (ruleId: string) => {
    if (!exigirSesion('Inicia sesión para usar el asistente de IA.')) return
    setIsProcessing(true)
    setExplainResult(null)
    try {
      const res = await assistantApi.explainRule({
        rule_id: ruleId,
        context: storyInput.slice(0, 200),
      })
      setExplainResult(res)
    } catch {
      addToast('error', 'No se pudo obtener la explicación de la regla.')
    } finally {
      setIsProcessing(false)
    }
  }

  const copyToClipboard = (text: string, fieldId: string) => {
    navigator.clipboard.writeText(text)
    setCopiedField(fieldId)
    addToast('info', 'Texto copiado al portapapeles.')
    setTimeout(() => setCopiedField(null), 2500)
  }

  const handleApplyToPlayground = () => {
    if (improvedResult) {
      window.dispatchEvent(
        new CustomEvent('hucheck:apply-assistant-story', {
          detail: {
            text: improvedResult.historia_reescrita,
            criteria: improvedResult.criterios_sugeridos,
          },
        })
      )
      if (onApplyImprovedStory) {
        onApplyImprovedStory(
          improvedResult.historia_reescrita,
          improvedResult.criterios_sugeridos
        )
      }
      addToast('success', 'Historia y criterios aplicados correctamente.')
      closeAIAssistantModal()
    }
  }

  if (!isAIAssistantModalOpen) return null

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-velo backdrop-blur-md animate-fade-in"
      role="dialog"
      aria-modal="true"
      aria-labelledby="ai-assistant-title"
      onClick={closeAIAssistantModal}
    >
      <div
        className="relative w-full max-w-4xl max-h-[92vh] flex flex-col bg-hoja border border-linea text-slate-100 rounded-2xl sm:rounded-3xl shadow-[0_25px_60px_-15px_rgba(0,0,0,0.85)] overflow-hidden border-t-4 border-t-enlace animate-fade-in-up"
        onClick={(e) => e.stopPropagation()}
      >
        {/* Cabecera */}
        <div className="px-6 py-4 border-b border-linea bg-papel flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-xl bg-hueco border border-linea-fuerte flex items-center justify-center shadow-[0_0_15px_rgba(195,215,48,0.2)] text-enlace font-bold">
              <Sparkles className="w-5 h-5 animate-pulse text-enlace" />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <h2 id="ai-assistant-title" className="text-lg font-heading font-extrabold text-tinta">
                  Asistente de IA Generativa & Refactorización UTS
                </h2>
                <span className="px-2 py-0.5 text-xs font-mono font-bold rounded-full bg-hueco text-enlace border border-linea-fuerte">
                  Sprint 7
                </span>
              </div>
              <p className="text-xs text-tinta-suave">
                Arquitectura desacoplada: Google Gemini & Motor Heurístico UTS (100% offline)
              </p>
            </div>
          </div>

          <div className="flex items-center gap-3">
            {/* Status pill */}
            <div className="hidden sm:flex items-center gap-2 px-3 py-1.5 rounded-full bg-hoja border border-linea text-xs">
              <span className="w-2 h-2 rounded-full bg-accion animate-ping" />
              <Cpu className="w-3.5 h-3.5 text-enlace" />
              <span className="text-slate-200 font-semibold capitalize font-mono text-[11px]">
                {status?.proveedor_activo?.replace('_', ' ') || 'Detectando motor...'}
              </span>
              <button
                onClick={fetchStatus}
                title="Recargar estado"
                className="text-tinta-suave hover:text-enlace ml-1 transition-colors"
              >
                <RefreshCw className={`w-3 h-3 ${isLoadingStatus ? 'animate-spin' : ''}`} />
              </button>
            </div>

            <button
              onClick={closeAIAssistantModal}
              aria-label="Cerrar modal"
              className="p-1.5 rounded-lg text-tinta-suave hover:text-tinta hover:bg-hueco border border-transparent hover:border-linea transition-colors"
            >
              <X className="w-5 h-5" />
            </button>
          </div>
        </div>

        {/* Barra de pestañas */}
        <div className="flex border-b border-linea bg-papel px-6 gap-2 overflow-x-auto">
          <button
            onClick={() => setActiveTab('improve')}
            className={`py-3 px-4 text-xs font-heading font-bold border-b-2 flex items-center gap-2 transition-all ${
              activeTab === 'improve'
                ? 'border-enlace text-enlace bg-hoja'
                : 'border-transparent text-tinta-suave hover:text-tinta hover:bg-hueco'
            }`}
          >
            <Bot className="w-4 h-4" />
            Reescritura Canónica INVEST
          </button>
          <button
            onClick={() => setActiveTab('criteria')}
            className={`py-3 px-4 text-xs font-heading font-bold border-b-2 flex items-center gap-2 transition-all ${
              activeTab === 'criteria'
                ? 'border-enlace text-enlace bg-hoja'
                : 'border-transparent text-tinta-suave hover:text-tinta hover:bg-hueco'
            }`}
          >
            <Zap className="w-4 h-4" />
            Generador BDD Gherkin
          </button>
          <button
            onClick={() => {
              setActiveTab('explain')
              if (!explainResult) handleExplainRule(selectedRule)
            }}
            className={`py-3 px-4 text-xs font-heading font-bold border-b-2 flex items-center gap-2 transition-all ${
              activeTab === 'explain'
                ? 'border-enlace text-enlace bg-hoja'
                : 'border-transparent text-tinta-suave hover:text-tinta hover:bg-hueco'
            }`}
          >
            <BookOpen className="w-4 h-4" />
            Tutor de Reglas UTS
          </button>
        </div>

        {/* Contenido scrolleable */}
        <div className="p-6 overflow-y-auto space-y-6 flex-1 text-sm bg-hoja text-slate-200">
          {/* TAB 1: REESCRITURA */}
          {activeTab === 'improve' && (
            <div className="space-y-5">
              <div>
                <label className="label text-tinta-suave">
                  Historia de Usuario de origen:
                </label>
                <textarea
                  value={storyInput}
                  onChange={(e) => setStoryInput(e.target.value)}
                  placeholder="Ej: Quiero consultar mis notas rapidamente y facil..."
                  rows={3}
                  className="textarea bg-papel border-linea text-tinta placeholder-tinta-suave focus:border-enlace focus:ring-1 focus:ring-enlace"
                />
              </div>

              {/* Criterios de Aceptación de origen (para refactorizar con IA) */}
              <div className="space-y-2">
                <div className="flex items-center justify-between">
                  <label className="text-xs font-bold text-tinta-suave uppercase tracking-wider">
                    Criterios de Aceptación actuales ({criteriaInput.filter((c) => c.trim()).length}):
                  </label>
                  <button
                    type="button"
                    onClick={() => setCriteriaInput([...criteriaInput, ''])}
                    className="text-[11px] font-bold text-enlace hover:text-accion-hover flex items-center gap-1 px-2.5 py-1 rounded-lg border border-linea-fuerte bg-hueco transition-colors"
                  >
                    <Plus className="w-3 h-3" />
                    <span>Agregar Criterio</span>
                  </button>
                </div>

                {criteriaInput.length === 0 ? (
                  <p className="text-[11px] text-tinta-suave italic">
                    Sin criterios previos (el asistente generará 3 escenarios BDD Gherkin automáticamente, o puedes agregar tus propios criterios aquí para que la IA los refactorice).
                  </p>
                ) : (
                  <div className="space-y-1.5 max-h-36 overflow-y-auto pr-1">
                    {criteriaInput.map((crit, idx) => (
                      <div key={idx} className="flex items-center gap-2">
                        <span className="w-6 h-6 rounded bg-hueco border border-linea text-[11px] font-bold text-tinta-suave flex items-center justify-center shrink-0">
                          {idx + 1}
                        </span>
                        <input
                          type="text"
                          value={crit}
                          onChange={(e) => {
                            const updated = [...criteriaInput]
                            updated[idx] = e.target.value
                            setCriteriaInput(updated)
                          }}
                          placeholder="Criterio a refactorizar (ej: que valide la clave o Dado que / Cuando / Entonces)..."
                          className="input bg-papel border-linea text-tinta text-xs py-1.5 px-3 flex-1"
                        />
                        <button
                          type="button"
                          onClick={() => setCriteriaInput(criteriaInput.filter((_, i) => i !== idx))}
                          className="p-1.5 text-tinta-suave hover:text-rose-400 rounded hover:bg-arcilla-fondo transition-colors"
                          title="Eliminar criterio"
                        >
                          <Trash2 className="w-3.5 h-3.5" />
                        </button>
                      </div>
                    ))}
                  </div>
                )}
              </div>

              <div className="flex flex-wrap items-center justify-between gap-3">
                <div className="flex items-center gap-2 text-xs text-tinta-suave">
                  <ShieldCheck className="w-4 h-4 text-enlace" />
                  <span>Protección activa: Sanitización XSS y neutralización de Prompt Injection (OWASP).</span>
                </div>
                <button
                  onClick={handleImprove}
                  disabled={isProcessing || !storyInput.trim()}
                  className="btn-primary text-xs px-5 py-2.5 flex items-center gap-2 shadow-[0_0_20px_rgba(195,215,48,0.35)] font-heading font-bold"
                >
                  {isProcessing ? (
                    <>
                      <RefreshCw className="w-4 h-4 animate-spin" />
                      Procesando con IA...
                    </>
                  ) : (
                    <>
                      <Sparkles className="w-4 h-4" />
                      Reescribir al Estándar Canónico UTS
                    </>
                  )}
                </button>
              </div>

              {/* Resultado de la reescritura */}
              {improvedResult && (!improvedResult.historia_reescrita || improvedResult.es_valida === false) ? (
                <div className="p-5 rounded-xl bg-[#2A1313] border border-[#EF4444]/50 text-red-100 space-y-3 animate-fade-in shadow-xl">
                  <div className="flex items-center gap-2 text-red-400 font-bold font-heading text-sm">
                    <AlertTriangle className="w-5 h-5 text-red-400 flex-shrink-0" />
                    <span>Entrada Rechazada: Caracteres Aleatorios o Sin Sentido</span>
                  </div>
                  <div className="text-xs text-red-200/90 leading-relaxed font-sans bg-[#1B0C0C] p-3 rounded-lg border border-[#EF4444]/20">
                    {improvedResult.explicacion_cambios?.[0] || 'El texto ingresado contiene caracteres aleatorios o carece de sentido lingüístico. Por favor ingresa una idea o requerimiento funcional real.'}
                  </div>
                  <div className="text-[11px] text-tinta-suave font-mono flex items-center gap-1.5">
                    <span className="text-enlace font-bold">💡 Estándar UTS:</span>
                    <span>Escribe una historia válida con formato: «Como [rol], quiero [acción], para [beneficio]».</span>
                  </div>
                </div>
              ) : improvedResult ? (
                <div className="p-4 rounded-xl bg-papel border border-linea space-y-4 animate-fade-in">
                  <div className="flex items-center justify-between">
                    <span className="text-xs font-heading font-bold text-tinta flex items-center gap-1.5">
                      <CheckCircle2 className="w-4 h-4 text-enlace" />
                      Historia Optimizada (INVEST)
                    </span>
                    <div className="flex items-center gap-2">
                      <span className="text-[11px] font-mono text-tinta-suave bg-hueco border border-linea px-2 py-0.5 rounded-md font-semibold">
                        {improvedResult.proveedor_usado} · {improvedResult.latencia_ms}ms
                      </span>
                      <button
                        onClick={() => copyToClipboard(improvedResult.historia_reescrita, 'improved_story')}
                        className="p-1.5 rounded text-tinta-suave hover:text-enlace hover:bg-hueco transition-colors"
                        title="Copiar historia"
                      >
                        {copiedField === 'improved_story' ? (
                          <Check className="w-4 h-4 text-enlace" />
                        ) : (
                          <Copy className="w-4 h-4" />
                        )}
                      </button>
                    </div>
                  </div>

                  <div className="p-3.5 rounded-xl bg-hueco border border-linea-fuerte text-tinta font-medium text-sm leading-relaxed shadow-sm">
                    {improvedResult.historia_reescrita}
                  </div>

                  {/* Criterios BDD sugeridos */}
                  {improvedResult.criterios_sugeridos?.length > 0 && (
                    <div className="space-y-2">
                      <div className="text-[10px] uppercase font-bold tracking-wider text-tinta-suave font-mono">
                        Criterios BDD Gherkin sugeridos:
                      </div>
                      <div className="space-y-1.5">
                        {improvedResult.criterios_sugeridos.map((c, i) => (
                          <div
                            key={i}
                            className="p-2.5 rounded-lg bg-hueco border border-linea text-xs font-mono text-enlace flex items-start justify-between gap-2 shadow-sm"
                          >
                            <span>{c}</span>
                            <button
                              onClick={() => copyToClipboard(c, `crit_${i}`)}
                              className="text-tinta-suave hover:text-enlace flex-shrink-0 transition-colors"
                            >
                              {copiedField === `crit_${i}` ? (
                                <Check className="w-3.5 h-3.5 text-enlace" />
                              ) : (
                                <Copy className="w-3.5 h-3.5" />
                              )}
                            </button>
                          </div>
                        ))}
                      </div>
                    </div>
                  )}

                  {/* Explicación de los cambios */}
                  {improvedResult.explicacion_cambios?.length > 0 && (
                    <div className="space-y-1.5 pt-2 border-t border-linea">
                      <div className="text-[10px] uppercase font-bold tracking-wider text-tinta-suave font-mono">
                        Justificación y mejoras aplicadas:
                      </div>
                      <ul className="space-y-1 text-xs text-tinta-suave">
                        {improvedResult.explicacion_cambios.map((cambio, idx) => (
                          <li key={idx} className="flex items-start gap-1.5">
                            <span className="text-enlace font-bold">•</span>
                            <span>{cambio}</span>
                          </li>
                        ))}
                      </ul>
                    </div>
                  )}

                  {/* Botón Aplicar a Playground */}
                  {onApplyImprovedStory && (
                    <div className="pt-2 flex justify-end">
                      <button
                        onClick={handleApplyToPlayground}
                        className="btn-primary text-xs px-4 py-2 flex items-center gap-2 shadow-[0_0_15px_rgba(195,215,48,0.3)] font-heading font-bold"
                      >
                        <ArrowRight className="w-4 h-4" />
                        Reemplazar en el Constructor
                      </button>
                    </div>
                  )}
                </div>
              ) : null}
            </div>
          )}

          {/* TAB 2: GENERADOR DE CRITERIOS */}
          {activeTab === 'criteria' && (
            <div className="space-y-5">
              <div>
                <label className="label text-tinta-suave">
                  Historia de Usuario base:
                </label>
                <textarea
                  value={storyInput}
                  onChange={(e) => setStoryInput(e.target.value)}
                  placeholder="Como [rol], quiero [acción], para [beneficio]..."
                  rows={3}
                  className="textarea bg-papel border-linea text-tinta placeholder-tinta-suave focus:border-enlace focus:ring-1 focus:ring-enlace"
                />
              </div>

              <div className="flex justify-end">
                <button
                  onClick={handleGenerateCriteria}
                  disabled={isProcessing || !storyInput.trim()}
                  className="btn-primary text-xs px-5 py-2.5 flex items-center gap-2 shadow-[0_0_20px_rgba(195,215,48,0.35)] font-heading font-bold"
                >
                  {isProcessing ? (
                    <>
                      <RefreshCw className="w-4 h-4 animate-spin" />
                      Generando Gherkin...
                    </>
                  ) : (
                    <>
                      <Zap className="w-4 h-4" />
                      Generar 3 Escenarios BDD Gherkin
                    </>
                  )}
                </button>
              </div>

              {criteriaResult && (criteriaResult.total === 0 || criteriaResult.criterios?.[0]?.startsWith('⚠️')) ? (
                <div className="p-5 rounded-xl bg-[#2A1313] border border-[#EF4444]/50 text-red-100 space-y-3 animate-fade-in shadow-xl">
                  <div className="flex items-center gap-2 text-red-400 font-bold font-heading text-sm">
                    <AlertTriangle className="w-5 h-5 text-red-400 flex-shrink-0" />
                    <span>Entrada Rechazada: No se pueden generar escenarios BDD</span>
                  </div>
                  <div className="text-xs text-red-200/90 leading-relaxed font-sans bg-[#1B0C0C] p-3 rounded-lg border border-[#EF4444]/20">
                    {criteriaResult.criterios?.[0] || 'El texto ingresado contiene caracteres aleatorios o carece de sentido lingüístico.'}
                  </div>
                </div>
              ) : criteriaResult ? (
                <div className="p-4 rounded-xl bg-papel border border-linea space-y-3 animate-fade-in">
                  <div className="flex items-center justify-between">
                    <span className="text-xs font-heading font-bold text-tinta flex items-center gap-1.5">
                      <CheckCircle2 className="w-4 h-4 text-enlace" />
                      {criteriaResult.total} Escenarios BDD Sintetizados
                    </span>
                    <span className="text-[11px] font-mono text-tinta-suave bg-hueco border border-linea px-2 py-0.5 rounded-md font-semibold">
                      {criteriaResult.proveedor_usado} · {criteriaResult.latencia_ms}ms
                    </span>
                  </div>

                  <div className="space-y-2">
                    {criteriaResult.criterios.map((c, i) => (
                      <div
                        key={i}
                        className="p-3 rounded-lg bg-hueco border border-linea text-xs font-mono text-enlace flex items-start justify-between gap-3 shadow-sm"
                      >
                        <div className="leading-relaxed">{c}</div>
                        <button
                          onClick={() => copyToClipboard(c, `crit_tab2_${i}`)}
                          className="text-tinta-suave hover:text-enlace flex-shrink-0 transition-colors"
                          title="Copiar escenario"
                        >
                          {copiedField === `crit_tab2_${i}` ? (
                            <Check className="w-4 h-4 text-enlace" />
                          ) : (
                            <Copy className="w-4 h-4" />
                          )}
                        </button>
                      </div>
                    ))}
                  </div>
                </div>
              ) : null}
            </div>
          )}

          {/* TAB 3: TUTOR PEDAGÓGICO DE REGLAS */}
          {activeTab === 'explain' && (
            <div className="space-y-5">
              <div className="flex flex-wrap items-center gap-3">
                <label className="text-[11px] uppercase font-bold tracking-wider text-tinta-suave font-mono">
                  Selecciona la regla pedagógica UTS:
                </label>
                <select
                  value={selectedRule}
                  onChange={(e) => {
                    setSelectedRule(e.target.value)
                    handleExplainRule(e.target.value)
                  }}
                  className="input max-w-md py-1.5 text-xs bg-papel border-linea text-tinta focus:border-enlace"
                >
                  <option value="E004" className="bg-hoja text-tinta">E004 · Orden Invertido (Beneficio antes de Rol)</option>
                  <option value="E001" className="bg-hoja text-tinta">E001 · Falta de Rol de Usuario Canónico</option>
                  <option value="E002" className="bg-hoja text-tinta">E002 · Falta de Acción Funcional (Infinitivo)</option>
                  <option value="E003" className="bg-hoja text-tinta">E003 · Falta de Beneficio de Negocio</option>
                  <option value="C001" className="bg-hoja text-tinta">C001 · Términos Vagos o Subjetivos (INVEST)</option>
                  <option value="C003" className="bg-hoja text-tinta">C003 · Doble Negación en Requisitos</option>
                  <option value="A001" className="bg-hoja text-tinta">A001 · Historia Compuesta (No Atómica)</option>
                  <option value="CA001" className="bg-hoja text-tinta">CA001 · Ausencia Total de Criterios BDD</option>
                  <option value="CA002" className="bg-hoja text-tinta">CA002 · Criterio Sin Formato Gherkin</option>
                </select>
              </div>

              {explainResult ? (
                <div className="p-5 rounded-xl bg-papel border border-linea space-y-4 animate-fade-in">
                  <div className="flex items-center gap-2">
                    <span className="px-2.5 py-1 rounded-md bg-hueco text-enlace border border-linea-fuerte font-mono font-bold text-xs">
                      {explainResult.id_regla}
                    </span>
                    <h3 className="font-heading font-bold text-tinta text-sm">
                      {explainResult.nombre}
                    </h3>
                  </div>

                  <div className="space-y-2">
                    <div className="text-[10px] uppercase font-bold tracking-wider text-tinta-suave font-mono">¿Por qué es un problema de calidad?</div>
                    <p className="text-xs text-tinta-suave leading-relaxed bg-hueco p-3.5 rounded-lg border border-linea">
                      {explainResult.explicacion}
                    </p>
                  </div>

                  <div className="space-y-2">
                    <div className="text-[10px] uppercase font-bold tracking-wider text-enlace font-mono flex items-center gap-1.5">
                      <CheckCircle2 className="w-3.5 h-3.5 text-enlace" />
                      Solución recomendada por la rúbrica UTS:
                    </div>
                    <p className="text-xs text-enlace leading-relaxed bg-hueco border border-linea-fuerte p-3.5 rounded-lg font-medium">
                      {explainResult.solucion_recomendada}
                    </p>
                  </div>
                </div>
              ) : isProcessing ? (
                <div className="p-8 text-center text-xs text-tinta-suave">
                  <RefreshCw className="w-5 h-5 animate-spin mx-auto mb-2 text-enlace" />
                  Consultando catálogo pedagógico UTS...
                </div>
              ) : null}
            </div>
          )}
        </div>

        {/* Pie del modal */}
        <div className="px-6 py-3.5 border-t border-linea bg-papel flex flex-wrap items-center justify-between gap-3 text-xs text-tinta-suave">
          <div className="flex items-center gap-2">
            <span className="font-heading font-bold text-tinta">Modo:</span>
            <span>Desacoplado con Contingencia Determinística Activa</span>
          </div>
          <button
            onClick={closeAIAssistantModal}
            className="btn-secondary text-xs px-4 py-1.5 bg-hueco hover:bg-linea text-tinta border border-linea transition-colors"
          >
            Cerrar
          </button>
        </div>
      </div>
    </div>
  )
}
