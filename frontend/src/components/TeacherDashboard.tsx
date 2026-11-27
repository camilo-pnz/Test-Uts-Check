import React, { useState, useEffect, useCallback } from 'react'
import { useQueryClient } from '@tanstack/react-query'
import { FileSpreadsheet, FileText, Loader2, Printer, RotateCcw } from 'lucide-react'
import { analyticsApi, exportsApi, projectsApi, requirementsApi, storiesApi } from '../api'
import { useAppStore } from '../store'
import type { Project, Story, ProjectAnalytics, Requirement } from '../types'
import { TeacherReviewModal } from './TeacherReviewModal'
import { SecurityBlocksPanel } from './SecurityBlocksPanel'
import { Chip } from './Banda'
import { BANDAS, bandaDePuntaje, bandaDeTexto } from './bandas'

const DIMENSIONES: Record<string, string> = {
  estructura: 'Estructura',
  claridad: 'Claridad',
  atomicidad: 'Atomicidad',
  estimabilidad: 'Estimabilidad',
  criterios_ac: 'Criterios de aceptación',
}

const FILTROS: [string, string][] = [
  ['TODAS', 'Todas'],
  ['APROBADA', 'Aprobadas'],
  ['REVISION', 'En revisión'],
  ['RECHAZADA', 'Rechazadas'],
  ['SIN_EVALUAR', 'Sin evaluar'],
]

const TITULO = 'text-[1.4rem] font-extrabold tracking-[-0.01em]'
const ROTULO_DATO = 'font-heading text-sm font-bold text-tinta-suave'
const CIFRA =
  'mt-1 font-heading text-[2.5rem] font-extrabold leading-none tracking-[-0.02em] lining-nums tabular-nums text-tinta'
const NOTA_DATO = 'mt-2 text-[0.9375rem] leading-snug text-tinta-suave'
const NUMERO =
  'grid h-[34px] w-[34px] place-items-center rounded-full bg-limon font-heading text-base font-extrabold text-sobre-limon'

export const TeacherDashboard: React.FC = () => {
  const { user, isAuthenticated, openAuthModal, addToast } = useAppStore()
  const queryClient = useQueryClient()

  // Proyectos
  const [projects, setProjects] = useState<Project[]>([])
  const [selectedProjectId, setSelectedProjectId] = useState<number | null>(null)
  const [isLoadingProjects, setIsLoadingProjects] = useState(true)

  // Datos analíticos
  const [analytics, setAnalytics] = useState<ProjectAnalytics | null>(null)
  const [stories, setStories] = useState<Story[]>([])
  const [requirements, setRequirements] = useState<Requirement[]>([])
  const [isLoadingData, setIsLoadingData] = useState(false)

  // Filtro de historias en tabla
  const [bandaFilter, setBandaFilter] = useState<string>('TODAS')

  // Modal de Valoración Docente
  const [reviewStory, setReviewStory] = useState<Story | null>(null)
  const [isReviewModalOpen, setIsReviewModalOpen] = useState(false)

  // Estado de exportaciones
  const [isExportingCsv, setIsExportingCsv] = useState(false)
  const [isExportingXlsx, setIsExportingXlsx] = useState(false)

  // Cargar proyectos disponibles
  useEffect(() => {
    const fetchProjects = async () => {
      setIsLoadingProjects(true)
      try {
        if (!isAuthenticated()) {
          // Si no está autenticado, proyectos vacíos o aviso
          setProjects([])
          setIsLoadingProjects(false)
          return
        }
        const data = await projectsApi.list()
        const permitted = data.filter((p) => {
          if (user?.role === 'DOCENTE') {
            return p.docente_id === user.id || p.owner_id === user.id || !p.docente_id
          }
          return true
        })
        setProjects(permitted)
        if (permitted.length > 0) {
          // Mantener proyecto previamente seleccionado si aún existe en data
          setSelectedProjectId((prev) => (prev && permitted.some((p) => p.id === prev) ? prev : permitted[0].id))
        } else {
          setSelectedProjectId(null)
        }
      } catch (err) {
        console.error('Error al cargar proyectos:', err)
        addToast('error', 'No se pudieron cargar los proyectos del docente.')
      } finally {
        setIsLoadingProjects(false)
      }
    }
    fetchProjects()
  }, [isAuthenticated, user, addToast])

  // Cargar analítica e historias cuando cambia el proyecto seleccionado
  const loadProjectData = useCallback(async (projectId: number) => {
    setIsLoadingData(true)
    try {
      const [analyticsResult, storiesResult, requirementsResult] = await Promise.allSettled([
        analyticsApi.getProjectAnalytics(projectId),
        storiesApi.list(projectId),
        requirementsApi.list(projectId),
      ])

      setRequirements(requirementsResult.status === 'fulfilled' ? requirementsResult.value : [])

      if (analyticsResult.status === 'fulfilled') {
        setAnalytics(analyticsResult.value)
      } else {
        console.warn('No se pudo cargar la analítica del proyecto:', analyticsResult.reason)
        setAnalytics(null)
      }

      if (storiesResult.status === 'fulfilled') {
        setStories(storiesResult.value)
      } else {
        console.error('Error al cargar historias:', storiesResult.reason)
        setStories([])
        addToast('error', 'Error al obtener historias del proyecto.')
      }
    } catch (err) {
      console.error('Error al cargar datos del proyecto:', err)
      addToast('error', 'Error al obtener datos del proyecto.')
    } finally {
      setIsLoadingData(false)
    }
  }, [addToast])

  useEffect(() => {
    if (selectedProjectId) {
      loadProjectData(selectedProjectId)
    }
  }, [selectedProjectId, loadProjectData])

  // Exportar CSV
  const handleExportCsv = async () => {
    if (!selectedProjectId) return
    setIsExportingCsv(true)
    try {
      const proj = projects.find((p) => p.id === selectedProjectId)
      await exportsApi.downloadCsv(selectedProjectId, proj?.name || 'proyecto')
      addToast('success', 'Archivo CSV generado y descargado correctamente.')
    } catch {
      addToast('error', 'Error al generar el reporte CSV.')
    } finally {
      setIsExportingCsv(false)
    }
  }

  // Exportar Excel XLSX
  const handleExportXlsx = async () => {
    if (!selectedProjectId) return
    setIsExportingXlsx(true)
    try {
      const proj = projects.find((p) => p.id === selectedProjectId)
      await exportsApi.downloadXlsx(selectedProjectId, proj?.name || 'proyecto')
      addToast('success', 'Libro Excel (.xlsx) generado y descargado con formato UTS.')
    } catch {
      addToast('error', 'Error al generar el archivo Excel.')
    } finally {
      setIsExportingXlsx(false)
    }
  }

  // Imprimir Reporte
  const handlePrint = () => {
    window.print()
  }

  const selectedProject = projects.find((p) => p.id === selectedProjectId)

  // Filtrado de historias
  const filteredStories = stories.filter((s) => {
    if (bandaFilter === 'TODAS') return true
    const ev = s.last_evaluation || (s.evaluations && s.evaluations.length > 0 ? s.evaluations[0] : null)
    if (bandaFilter === 'SIN_EVALUAR') return !ev
    if (!ev) return false
    const bandaNorm = (ev.banda || '').toLowerCase().replace('ó', 'o')
    if (bandaFilter === 'APROBADA') return bandaNorm.includes('aprobada')
    if (bandaFilter === 'REVISION') return bandaNorm.includes('revision')
    if (bandaFilter === 'RECHAZADA') return bandaNorm.includes('rechazada')
    return true
  })

  // Abrir modal de revisión para una historia
  const handleOpenReview = (story: Story) => {
    setReviewStory(story)
    setIsReviewModalOpen(true)
  }

  // Callback al guardar revisión
  const handleReviewSaved = () => {
    queryClient.invalidateQueries({ queryKey: ['stories'] })
    queryClient.invalidateQueries({ queryKey: ['story'] })
    queryClient.invalidateQueries({ queryKey: ['projects'] })
    if (selectedProjectId) {
      loadProjectData(selectedProjectId)
    }
  }

  if (!isAuthenticated()) {
    return (
      <div className="mx-auto w-full max-w-2xl px-4 py-16 sm:px-6">
        <h1 className="text-3xl font-extrabold tracking-[-0.02em]">Panel docente</h1>
        <span aria-hidden="true" className="mt-3.5 block h-[5px] w-14 rounded-[3px] bg-limon" />
        <p className="mt-4 text-[1.0625rem] leading-relaxed text-tinta-suave">
          Aquí revisas las historias de tus estudiantes, comparas tu valoración con la del
          evaluador y descargas los reportes. Ingresa con tu cuenta de docente para verlo.
        </p>
        <button type="button" onClick={() => openAuthModal('login')} className="boton-primario mt-6">
          Ingresar como docente
        </button>
      </div>
    )
  }

  // Sin historias evaluadas no hay promedio que calificar ni fallas que contar
  const sinEvaluadas = !analytics || analytics.historias_evaluadas === 0
  const bandas = analytics?.distribucion_bandas
  const distribucion = bandas
    ? ([
        ['aprobada', 'Aprobadas', bandas['Aprobada']],
        ['revision', 'En revisión', bandas['Requiere revisión'] ?? bandas['Requiere revision']],
        ['rechazada', 'Rechazadas', bandas['Rechazada']],
      ] as const)
    : []

  return (
    <div className="mx-auto w-full max-w-[1280px] space-y-6 px-4 pb-16 pt-10 sm:px-6 lg:px-8">
      {/* ── Título y descargas ── */}
      <header className="flex flex-wrap items-end justify-between gap-x-8 gap-y-5">
        <div>
          <h1 className="text-[clamp(2.1rem,4.2vw,3rem)] font-extrabold leading-[1.08] tracking-[-0.02em]">
            Panel docente
          </h1>
          <span aria-hidden="true" className="mt-3.5 block h-[5px] w-14 rounded-[3px] bg-limon" />
          <p className="mt-4 max-w-[60ch] text-[1.1875rem] leading-relaxed text-tinta-suave">
            Revisa cómo van las historias de tus estudiantes y deja tu valoración.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2 print:hidden">
          <button
            type="button"
            onClick={handleExportXlsx}
            disabled={!selectedProjectId || isExportingXlsx}
            title="Descargar el libro de Excel (.xlsx)"
            className="boton-secundario"
          >
            {isExportingXlsx ? (
              <Loader2 aria-hidden="true" className="h-4 w-4 animate-spin" />
            ) : (
              <FileSpreadsheet aria-hidden="true" className="h-4 w-4" />
            )}
            Excel
          </button>
          <button
            type="button"
            onClick={handleExportCsv}
            disabled={!selectedProjectId || isExportingCsv}
            title="Descargar el archivo CSV"
            className="boton-secundario"
          >
            {isExportingCsv ? (
              <Loader2 aria-hidden="true" className="h-4 w-4 animate-spin" />
            ) : (
              <FileText aria-hidden="true" className="h-4 w-4" />
            )}
            CSV
          </button>
          <button
            type="button"
            onClick={handlePrint}
            title="Imprimir o guardar como PDF"
            className="boton-secundario"
          >
            <Printer aria-hidden="true" className="h-4 w-4" />
            Imprimir
          </button>
        </div>
      </header>

      {/* ── Proyecto que se está revisando ── */}
      <section
        aria-label="Proyecto"
        className="tarjeta flex flex-wrap items-end justify-between gap-x-8 gap-y-4 p-5 sm:p-6"
      >
        <div className="min-w-0 flex-1 basis-72">
          <label htmlFor="docente-proyecto" className="rotulo">
            Proyecto
          </label>
          {isLoadingProjects ? (
            <p role="status" className="flex items-center gap-2 text-tinta-suave">
              <Loader2 aria-hidden="true" className="h-4 w-4 animate-spin" /> Cargando proyectos…
            </p>
          ) : projects.length === 0 ? (
            <p className="text-tinta-suave">
              Todavía no hay proyectos. Aparecerán aquí cuando un estudiante cree el suyo.
            </p>
          ) : (
            <select
              id="docente-proyecto"
              value={selectedProjectId || ''}
              onChange={(e) => setSelectedProjectId(Number(e.target.value))}
              className="campo max-w-xl cursor-pointer"
            >
              {projects.map((p) => {
                const isMine = user?.role === 'DOCENTE' && p.docente_id === user.id
                const nota = isMine ? ' · asignado a mí' : !p.docente_id ? ' · sin docente' : ''
                const studentLabel =
                  p.estudiante?.full_name ||
                  (p.owner && p.owner.role === 'ESTUDIANTE' ? p.owner.full_name : null)
                return (
                  <option key={p.id} value={p.id}>
                    {p.name}
                    {studentLabel ? ` · ${studentLabel}` : ''}
                    {nota}
                  </option>
                )
              })}
            </select>
          )}
        </div>

        {selectedProject && (
          <div className="flex flex-wrap items-center gap-x-6 gap-y-2 text-[0.9375rem] text-tinta-suave">
            <span>
              Estudiante:{' '}
              <strong className="font-semibold text-tinta">
                {selectedProject.estudiante?.full_name ||
                  selectedProject.owner?.full_name ||
                  'sin asignar'}
              </strong>
            </span>
            {selectedProject.docente && (
              <span>
                Docente:{' '}
                <strong className="font-semibold text-tinta">
                  {selectedProject.docente.full_name}
                </strong>
              </span>
            )}
            <button
              type="button"
              onClick={() => selectedProjectId && loadProjectData(selectedProjectId)}
              disabled={isLoadingData}
              className="boton-quieto -mx-3 px-3"
            >
              <RotateCcw
                aria-hidden="true"
                className={`h-4 w-4 ${isLoadingData ? 'animate-spin' : ''}`}
              />
              Actualizar
            </button>
          </div>
        )}
      </section>

      {isLoadingData ? (
        <div role="status" className="tarjeta space-y-3.5 p-6 sm:p-7">
          <p className="font-heading text-[1.35rem] font-extrabold">Reuniendo los datos…</p>
          <div className="h-1 overflow-hidden rounded-full bg-hueco">
            <div className="animar-leer h-full w-2/5 rounded-full bg-enlace" />
          </div>
          <p className="text-tinta-suave">Calculo promedios, bandas y hallazgos del proyecto.</p>
        </div>
      ) : !analytics ? (
        <div className="tarjeta p-6 sm:p-7">
          <p className="font-heading text-[1.35rem] font-extrabold">
            Elige un proyecto para ver su reporte.
          </p>
          <p className="mt-2 text-tinta-suave">
            Verás el promedio del evaluador, tu valoración y las historias una por una.
          </p>
        </div>
      ) : (
        <>
          {/* ── 1. Resumen del proyecto ── */}
          <section aria-labelledby="titulo-resumen" className="tarjeta p-6 sm:p-7">
            <h2 id="titulo-resumen" className={TITULO}>
              Resumen del proyecto
            </h2>
            <dl className="mt-5 grid grid-cols-1 gap-x-8 gap-y-6 sm:grid-cols-2 lg:grid-cols-4 lg:divide-x lg:divide-linea">
              <div>
                <dt className={ROTULO_DATO}>Historias</dt>
                <dd className={CIFRA}>{analytics.total_historias}</dd>
                <dd className={NOTA_DATO}>
                  {analytics.historias_evaluadas} evaluadas ({analytics.cobertura_evaluacion_pct}%)
                  · {analytics.historias_con_revision_docente} con tu valoración
                </dd>
              </div>

              <div className="lg:pl-8">
                <dt className={ROTULO_DATO}>Promedio del evaluador</dt>
                {sinEvaluadas ? (
                  <>
                    <dd className={CIFRA}>
                      <span className="text-xl font-semibold text-tinta-suave">Sin evaluar</span>
                    </dd>
                    <dd className={NOTA_DATO}>Aparece cuando se evalúe la primera historia</dd>
                  </>
                ) : (
                  <>
                    <dd className={`${CIFRA} flex flex-wrap items-center gap-x-3 gap-y-1`}>
                      {analytics.score_promedio_auto}
                      <Chip banda={bandaDePuntaje(analytics.score_promedio_auto)} />
                    </dd>
                    <dd className={NOTA_DATO}>
                      Lo más débil:{' '}
                      <strong className="font-semibold text-tinta">
                        {DIMENSIONES[analytics.dimension_mas_critica] ??
                          analytics.dimension_mas_critica}
                      </strong>
                    </dd>
                  </>
                )}
              </div>

              <div className="lg:pl-8">
                <dt className={ROTULO_DATO}>Promedio de tu valoración</dt>
                <dd className={CIFRA}>
                  {analytics.score_promedio_docente !== null ? (
                    analytics.score_promedio_docente
                  ) : (
                    <span className="text-xl font-semibold text-tinta-suave">Sin valorar</span>
                  )}
                </dd>
                <dd className={NOTA_DATO}>
                  {analytics.score_promedio_docente !== null
                    ? `Sobre ${analytics.historias_con_revision_docente} historias valoradas`
                    : 'Valora una historia para compararte con el evaluador'}
                </dd>
              </div>

              <div className="lg:pl-8">
                <dt className={ROTULO_DATO}>Coincidencia contigo</dt>
                <dd className={CIFRA}>
                  {analytics.concordancia_evaluadores ? (
                    `${analytics.concordancia_evaluadores.concordancia_exacta_banda_pct}%`
                  ) : (
                    <span className="text-xl font-semibold text-tinta-suave">Aún sin datos</span>
                  )}
                </dd>
                <dd className={NOTA_DATO}>
                  {analytics.concordancia_evaluadores ? (
                    <>
                      Misma banda en {analytics.concordancia_evaluadores.total_comparadas}{' '}
                      comparadas · diferencia media de{' '}
                      {analytics.concordancia_evaluadores.brecha_promedio_score > 0 ? '+' : ''}
                      {analytics.concordancia_evaluadores.brecha_promedio_score} puntos (
                      {analytics.concordancia_evaluadores.tendencia})
                    </>
                  ) : (
                    'Hace falta al menos una historia valorada por ti'
                  )}
                </dd>
              </div>
            </dl>
          </section>

          {/* ── 2. Bandas y dimensiones ── */}
          <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
            <section aria-labelledby="titulo-bandas" className="tarjeta space-y-5 p-6 sm:p-7">
              <div className="flex flex-wrap items-baseline justify-between gap-x-4 gap-y-1">
                <h2 id="titulo-bandas" className={TITULO}>
                  Cómo quedaron las historias
                </h2>
                <span className="text-[0.9375rem] text-tinta-suave">
                  {analytics.historias_evaluadas} evaluadas
                </span>
              </div>

              <div
                aria-hidden="true"
                className="flex h-3 gap-0.5 overflow-hidden rounded-full bg-hueco"
              >
                {distribucion.map(([banda, , dato]) => (
                  <div
                    key={banda}
                    style={{ width: `${dato?.porcentaje || 0}%` }}
                    className={`h-full transition-[width] duration-500 motion-reduce:transition-none ${BANDAS[banda].barra}`}
                  />
                ))}
              </div>

              <dl className="grid grid-cols-3 divide-x divide-linea">
                {distribucion.map(([banda, nombre, dato]) => {
                  const Icono = BANDAS[banda].Icono
                  return (
                    <div key={banda} className="px-4 first:pl-0">
                      <dt
                        className={`flex items-center gap-1.5 font-heading text-sm font-bold ${BANDAS[banda].texto}`}
                      >
                        <Icono aria-hidden="true" className="h-4 w-4 shrink-0" />
                        {nombre}
                      </dt>
                      <dd className="mt-1 font-heading text-3xl font-extrabold lining-nums tabular-nums text-tinta">
                        {dato?.count || 0}
                      </dd>
                      <dd className="text-sm tabular-nums text-tinta-suave">
                        {dato?.porcentaje || 0}%
                      </dd>
                    </div>
                  )
                })}
              </dl>

              <p className="flex flex-wrap items-center justify-between gap-x-4 gap-y-2 border-t-tema border-linea pt-4 text-[0.9375rem] text-tinta-suave">
                Historias que se repiten entre sí
                <span className="font-semibold text-tinta">
                  {analytics.indice_redundancia || 0}% ·{' '}
                  {(analytics.nivel_redundancia || 'BAJO').toLowerCase()}
                </span>
              </p>
            </section>

            <section aria-labelledby="titulo-dimensiones" className="tarjeta space-y-5 p-6 sm:p-7">
              <div className="flex flex-wrap items-baseline justify-between gap-x-4 gap-y-1">
                <h2 id="titulo-dimensiones" className={TITULO}>
                  Promedio por dimensión
                </h2>
                <span className="text-[0.9375rem] text-tinta-suave">La meta es 80</span>
              </div>

              <ul className="space-y-4">
                {Object.entries(DIMENSIONES).map(([key, label]) => {
                  const score = analytics.promedios_dimensiones[key] || 0
                  const banda = BANDAS[bandaDePuntaje(score)]
                  return (
                    <li key={key}>
                      <div className="flex items-baseline justify-between gap-3 text-[0.9375rem]">
                        <span className="text-tinta">{label}</span>
                        <b className={`tabular-nums ${sinEvaluadas ? 'text-tinta-suave' : banda.texto}`}>
                          {sinEvaluadas ? 'Sin datos' : score}
                        </b>
                      </div>
                      <div className="relative mt-1.5">
                        <div className="h-2 overflow-hidden rounded-full bg-hueco">
                          <div
                            className={`h-full rounded-full transition-[width] duration-500 motion-reduce:transition-none ${banda.barra}`}
                            style={{ width: `${Math.min(100, Math.max(0, score))}%` }}
                          />
                        </div>
                        <span
                          aria-hidden="true"
                          title="Meta: 80 puntos"
                          className="absolute -top-1 left-[80%] h-4 w-0.5 rounded-sm bg-tinta"
                        />
                      </div>
                    </li>
                  )
                })}
              </ul>
            </section>
          </div>

          {/* ── Cobertura de requerimientos (Sprint 8) ── */}
          <section aria-labelledby="titulo-cobertura" className="tarjeta space-y-4 p-6 sm:p-7">
            <div className="flex flex-wrap items-baseline justify-between gap-x-6 gap-y-1">
              <h2 id="titulo-cobertura" className={TITULO}>
                Cobertura de requerimientos
              </h2>
              {requirements.length > 0 && (
                <span className="text-[0.9375rem] text-tinta-suave">
                  {requirements.filter((r) => r.stories_count > 0).length} de {requirements.length}{' '}
                  con historias
                </span>
              )}
            </div>
            {requirements.length === 0 ? (
              <p className="text-tinta-suave">
                Este proyecto aún no tiene requerimientos. Agrégalos en el Producto Backlog para que
                el estudiante los desglose en historias de usuario.
              </p>
            ) : (
              <ul className="divide-y divide-linea">
                {requirements.map((req) => (
                  <li key={req.id} className="flex flex-wrap items-baseline justify-between gap-x-6 gap-y-1 py-2.5">
                    <span className="min-w-0">
                      <span className="font-mono text-sm font-bold text-enlace">{req.code}</span>{' '}
                      <span className="text-tinta">{req.title}</span>
                    </span>
                    <span
                      className={`text-[0.9375rem] ${req.stories_count === 0 ? 'font-semibold text-tinta' : 'text-tinta-suave'}`}
                    >
                      {req.stories_count === 0
                        ? 'Sin cubrir'
                        : `${req.stories_count} ${req.stories_count === 1 ? 'historia' : 'historias'}`}
                    </span>
                  </li>
                ))}
              </ul>
            )}
          </section>

          {/* ── 3. Lo que más se repite ── */}
          <section aria-labelledby="titulo-hallazgos" className="tarjeta p-6 sm:p-7">
            <h2 id="titulo-hallazgos" className={TITULO}>
              En qué fallan más
            </h2>
            <p className="mt-1 text-[0.9375rem] text-tinta-suave">
              Sirve para decidir qué repasar en clase.
            </p>

            {analytics.top_hallazgos_frecuentes.length === 0 ? (
              <p className="mt-4 text-tinta">
                {sinEvaluadas
                  ? 'Todavía no hay historias evaluadas en este proyecto.'
                  : 'No hay fallas repetidas: las historias de este proyecto van bien.'}
              </p>
            ) : (
              <ol className="mt-3 divide-y divide-linea">
                {analytics.top_hallazgos_frecuentes.map((th, i) => (
                  <li
                    key={th.id_regla}
                    className="grid grid-cols-[34px_1fr] gap-x-3.5 gap-y-1 py-4 md:grid-cols-[34px_1fr_auto]"
                  >
                    <span className={NUMERO}>{i + 1}</span>
                    <div>
                      <p className="font-heading text-[1.0625rem] font-bold leading-snug text-tinta">
                        {th.nombre}
                      </p>
                      <p className="mt-1 max-w-[70ch] leading-relaxed text-tinta-suave">
                        {th.sugerencia}
                      </p>
                    </div>
                    <p className="col-start-2 text-[0.9375rem] text-tinta-suave md:col-start-3 md:text-right">
                      <strong className="font-semibold tabular-nums text-tinta">
                        {th.porcentaje_historias}% de las historias
                      </strong>
                      <span className="block">
                        {th.frecuencia} {th.frecuencia === 1 ? 'vez' : 'veces'} ·{' '}
                        {th.severidad.toLowerCase()} · {th.id_regla}
                      </span>
                    </p>
                  </li>
                ))}
              </ol>
            )}
          </section>

          {/* ── 4. Historias y valoración ── */}
          <section aria-labelledby="titulo-historias" className="tarjeta space-y-5 p-6 sm:p-7">
            <div className="flex flex-wrap items-end justify-between gap-x-8 gap-y-4">
              <div>
                <h2 id="titulo-historias" className={TITULO}>
                  Historias para valorar
                </h2>
                <p className="mt-1 text-[0.9375rem] text-tinta-suave">
                  Pon tu nota y un comentario; el estudiante los verá en su proyecto.
                </p>
              </div>

              <div
                role="group"
                aria-label="Filtrar por banda"
                className="flex flex-wrap items-center gap-2 print:hidden"
              >
                {FILTROS.map(([id, nombre]) => (
                  <button
                    key={id}
                    type="button"
                    aria-pressed={bandaFilter === id}
                    onClick={() => setBandaFilter(id)}
                    className="ficha"
                  >
                    {nombre}
                  </button>
                ))}
              </div>
            </div>

            <div className="relative overflow-x-auto rounded-[10px] border-tema border-linea">
              <table className="w-full min-w-[760px] text-left text-[0.9375rem] text-tinta">
                <thead className="border-b-tema border-linea bg-papel font-heading text-sm text-tinta-suave">
                  <tr>
                    <th scope="col" className="px-4 py-3 font-bold">
                      Historia
                    </th>
                    <th scope="col" className="px-4 py-3 font-bold">
                      Autor
                    </th>
                    <th scope="col" className="px-4 py-3 font-bold">
                      Evaluador
                    </th>
                    <th scope="col" className="px-4 py-3 font-bold">
                      Tu valoración
                    </th>
                    <th scope="col" className="px-4 py-3 text-right font-bold print:hidden">
                      <span className="sr-only">Acción</span>
                    </th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-linea">
                  {filteredStories.length === 0 ? (
                    <tr>
                      <td colSpan={5} className="px-4 py-8 text-center text-tinta-suave">
                        {stories.length === 0
                          ? 'Este proyecto todavía no tiene historias.'
                          : 'Ninguna historia coincide con ese filtro.'}
                      </td>
                    </tr>
                  ) : (
                    filteredStories.map((story) => {
                      const latestEval =
                        story.last_evaluation ||
                        (story.evaluations && story.evaluations.length > 0
                          ? story.evaluations[0]
                          : null)
                      const review = story.latest_review

                      return (
                        <tr key={story.id} className="align-top transition-colors hover:bg-papel">
                          <td className="px-4 py-3.5">
                            <p className="max-w-sm font-heading font-bold leading-snug text-tinta">
                              {story.title}
                            </p>
                            <p className="mt-0.5 line-clamp-2 max-w-md text-sm text-tinta-suave">
                              {story.text}
                            </p>
                            <p className="mt-1 text-sm tabular-nums text-tinta-suave">
                              HU {story.id} · versión {story.version}
                            </p>
                          </td>
                          <td className="px-4 py-3.5 text-tinta-suave">
                            {story.author?.full_name || `Usuario ${story.author_id}`}
                          </td>
                          <td className="px-4 py-3.5">
                            {latestEval ? (
                              <span className="inline-flex flex-wrap items-center gap-2">
                                <b className="font-heading text-lg lining-nums tabular-nums">
                                  {latestEval.score_global}
                                </b>
                                <Chip banda={bandaDeTexto(latestEval.banda)} />
                              </span>
                            ) : (
                              <span className="text-tinta-suave">Sin evaluar</span>
                            )}
                          </td>
                          <td className="px-4 py-3.5">
                            {review ? (
                              <>
                                <span className="inline-flex flex-wrap items-center gap-2">
                                  <b className="font-heading text-lg lining-nums tabular-nums">
                                    {review.score_experto}
                                  </b>
                                  <Chip banda={bandaDeTexto(review.banda_experto)} />
                                </span>
                                {review.comentarios && (
                                  <p
                                    className="mt-1 line-clamp-2 max-w-[16rem] text-sm text-tinta-suave"
                                    title={review.comentarios}
                                  >
                                    «{review.comentarios}»
                                  </p>
                                )}
                              </>
                            ) : (
                              <span className="text-tinta-suave">Pendiente</span>
                            )}
                          </td>
                          <td className="px-4 py-3.5 text-right print:hidden">
                            <button
                              type="button"
                              onClick={() => handleOpenReview(story)}
                              className={`${review ? 'boton-secundario' : 'boton-primario'} min-h-[40px] px-4 text-sm`}
                            >
                              {review ? 'Editar' : 'Valorar'}
                              <span className="sr-only"> la historia {story.title}</span>
                            </button>
                          </td>
                        </tr>
                      )
                    })
                  )}
                </tbody>
              </table>
            </div>
          </section>
        </>
      )}

      {/* Bloqueos de seguridad: registro, reclamos y usuarios en pausa */}
      {isAuthenticated() && <SecurityBlocksPanel />}

      {/* Modal de Valoración Docente */}
      {reviewStory && (
        <TeacherReviewModal
          isOpen={isReviewModalOpen}
          onClose={() => {
            setIsReviewModalOpen(false)
            setReviewStory(null)
          }}
          story={reviewStory}
          existingReview={reviewStory.latest_review}
          onReviewSaved={handleReviewSaved}
        />
      )}
    </div>
  )
}
