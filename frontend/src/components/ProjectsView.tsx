import React, { useState } from 'react'
import { mensajeDeError } from '../api/client'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { projectsApi, storiesApi, semanticApi, authApi, requirementsApi } from '../api'
import { useAppStore } from '../store'
import { EvaluationDashboard } from './EvaluationDashboard'
import { TeacherReviewModal } from './TeacherReviewModal'
import { RoleBadge } from './RoleBadge'
import { CriteriaEditorModal } from './CriteriaEditorModal'
import { RequirementModal } from './RequirementModal'
import { Chip } from './Banda'
import { bandaDeTexto } from './bandas'
import type { Requirement, RequirementInput, Story } from '../types'
import {
  Plus,
  Sparkles,
  ChevronRight,
  RefreshCw,
  Edit3,
  Trash2,
  History,
  X,
  Loader2,
  TrendingUp,
  ArrowUpRight,
  ArrowDownRight,
  CheckCircle2,
  AlertTriangle,
  Check,
  Network,
  GraduationCap,
  UserCheck,
  ClipboardList,
} from 'lucide-react'

const DIMENSIONES: Record<string, string> = {
  estructura: 'Estructura',
  claridad: 'Claridad',
  atomicidad: 'Atomicidad',
  estimabilidad: 'Estimabilidad',
  criterios_ac: 'Criterios de aceptación',
}

const TITULO = 'text-[1.4rem] font-extrabold tracking-[-0.01em]'

const TIPO_REQ: Record<string, string> = { FUNCIONAL: 'Funcional', NO_FUNCIONAL: 'No funcional' }
const PRIORIDAD_REQ: Record<string, string> = { ALTA: 'Alta', MEDIA: 'Media', BAJA: 'Baja' }
const SELECT_REQ =
  'w-full px-3.5 py-2.5 bg-uts-papel border border-uts-arena rounded-xl text-xs text-uts-tinta focus:outline-none focus:border-uts-verde-escudo'

interface Props {
  initialStoryDraft?: { text: string; criteria?: string[] } | null
}

export const ProjectsView: React.FC<Props> = ({ initialStoryDraft }) => {
  const { user, isAuthenticated, openAuthModal, addToast } = useAppStore()
  const queryClient = useQueryClient()

  // Estados locales
  const [selectedProjectId, setSelectedProjectId] = useState<number | null>(null)
  const [selectedStoryId, setSelectedStoryId] = useState<number | null>(null)

  // Modales
  const [isNewProjectModalOpen, setIsNewProjectModalOpen] = useState(false)
  const [isNewStoryModalOpen, setIsNewStoryModalOpen] = useState(false)
  const [isHistoryModalOpen, setIsHistoryModalOpen] = useState(false)
  const [isEditStoryModalOpen, setIsEditStoryModalOpen] = useState(false)
  const [isCompareModalOpen, setIsCompareModalOpen] = useState(false)
  const [isMatrixModalOpen, setIsMatrixModalOpen] = useState(false)
  const [isReviewModalOpen, setIsReviewModalOpen] = useState(false)
  const [reviewStory, setReviewStory] = useState<Story | null>(null)
  const [isProjectCriteriaOpen, setIsProjectCriteriaOpen] = useState(false)
  const [isTeacherCriteriaOpen, setIsTeacherCriteriaOpen] = useState(false)
  // Requerimientos del docente (Sprint 8): modal de alta/edición y enlace de la HU
  const [reqModal, setReqModal] = useState<{ inicial: Requirement | null } | null>(null)
  const [storyRequirementId, setStoryRequirementId] = useState<number | null>(null)
  const [editStoryRequirementId, setEditStoryRequirementId] = useState<number | null>(null)

  // Form states - Proyecto
  const [projectName, setProjectName] = useState('')
  const [projectDesc, setProjectDesc] = useState('')
  const [projectDocenteId, setProjectDocenteId] = useState<number | null>(null)
  const [projectEstudianteId, setProjectEstudianteId] = useState<number | null>(null)

  // Form states - Historia
  const [storyTitle, setStoryTitle] = useState('')
  const [storyText, setStoryText] = useState(initialStoryDraft?.text || '')
  const [storyCriteria, setStoryCriteria] = useState<string[]>(
    initialStoryDraft?.criteria || ['Dado que..., cuando..., entonces...']
  )

  // Form states - Editar Historia
  const [editStoryTitle, setEditStoryTitle] = useState('')
  const [editStoryText, setEditStoryText] = useState('')
  const [editStoryCriteria, setEditStoryCriteria] = useState<string[]>([])

  // ─── Queries ───────────────────────────────────────────────────────────────
  const {
    data: projects = [],
    isLoading: loadingProjects,
  } = useQuery({
    queryKey: ['projects'],
    queryFn: projectsApi.list,
    enabled: isAuthenticated(),
  })

  // Filtrar proyectos según rol:
  // Si es DOCENTE: solo proyectos asignados a él (docente_id === user.id || owner_id === user.id)
  // o proyectos sin docente asignado (!proj.docente_id).
  // Excluye estrictamente los que ya tienen asignado a otro docente.
  const filteredProjects = React.useMemo(() => {
    if (!projects || projects.length === 0) return []
    if (user?.role === 'DOCENTE') {
      return projects.filter(
        (proj) =>
          proj.docente_id === user.id ||
          proj.owner_id === user.id ||
          !proj.docente_id
      )
    }
    return projects
  }, [projects, user])

  // Auto-seleccionar primer proyecto si existe y no hay seleccionado o el seleccionado ya no es visible
  React.useEffect(() => {
    if (filteredProjects.length > 0) {
      if (selectedProjectId === null || !filteredProjects.some((p) => p.id === selectedProjectId)) {
        setSelectedProjectId(filteredProjects[0].id)
      }
    } else if (filteredProjects.length === 0 && selectedProjectId !== null) {
      setSelectedProjectId(null)
    }
  }, [filteredProjects, selectedProjectId])

  // Historias del proyecto seleccionado
  const {
    data: stories = [],
    isLoading: loadingStories,
  } = useQuery({
    queryKey: ['stories', selectedProjectId],
    queryFn: () => (selectedProjectId ? storiesApi.list(selectedProjectId) : Promise.resolve([])),
    enabled: !!selectedProjectId && isAuthenticated(),
  })

  // Requerimientos del docente del proyecto seleccionado (Sprint 8)
  const { data: requirements = [] } = useQuery({
    queryKey: ['requirements', selectedProjectId],
    queryFn: () =>
      selectedProjectId ? requirementsApi.list(selectedProjectId) : Promise.resolve([]),
    enabled: !!selectedProjectId && isAuthenticated(),
  })

  // Detalle de la historia seleccionada
  const {
    data: selectedStory,
  } = useQuery({
    queryKey: ['story', selectedStoryId],
    queryFn: () => (selectedStoryId ? storiesApi.get(selectedStoryId) : Promise.resolve(null)),
    enabled: !!selectedStoryId && isAuthenticated(),
  })

  // Historial de evaluaciones de la historia seleccionada
  const { data: storyHistory = [], isLoading: loadingHistory } = useQuery({
    queryKey: ['story-history', selectedStoryId],
    queryFn: () => (selectedStoryId ? storiesApi.getHistory(selectedStoryId) : Promise.resolve([])),
    enabled: !!selectedStoryId && (isHistoryModalOpen || isCompareModalOpen) && isAuthenticated(),
  })

  // Comparación de evolución con versión previa (Sprint 4)
  const {
    data: comparisonData,
    isLoading: loadingComparison,
    error: comparisonError,
  } = useQuery({
    queryKey: ['story-comparison', selectedStoryId],
    queryFn: () => (selectedStoryId ? storiesApi.compare(selectedStoryId) : Promise.resolve(null)),
    enabled: !!selectedStoryId && (isCompareModalOpen || isHistoryModalOpen) && isAuthenticated(),
    retry: false,
  })

  // Matriz de similitud del proyecto (Sprint 5)
  const {
    data: projectMatrix,
    isLoading: loadingMatrix,
  } = useQuery({
    queryKey: ['project-matrix', selectedProjectId],
    queryFn: () => (selectedProjectId ? semanticApi.getProjectMatrix(selectedProjectId) : Promise.resolve(null)),
    enabled: !!selectedProjectId && isMatrixModalOpen && isAuthenticated(),
  })

  // Duplicados de la historia en el proyecto (Sprint 5)
  const {
    data: storyDuplicates,
    isLoading: loadingDuplicates,
  } = useQuery({
    queryKey: ['story-duplicates', selectedStoryId],
    queryFn: () => (selectedStoryId ? semanticApi.getStoryDuplicates(selectedStoryId) : Promise.resolve(null)),
    enabled: !!selectedStoryId && isAuthenticated(),
  })

  // Usuarios disponibles para asignaciones de proyecto
  const { data: estudiantes = [] } = useQuery({
    queryKey: ['users-estudiantes'],
    queryFn: () => authApi.getUsers('ESTUDIANTE'),
    enabled: isAuthenticated() && isNewProjectModalOpen,
  })

  // ─── Mutations ─────────────────────────────────────────────────────────────
  const createProjectMutation = useMutation({
    mutationFn: projectsApi.create,
    onSuccess: (newProj) => {
      queryClient.invalidateQueries({ queryKey: ['projects'] })
      setSelectedProjectId(newProj.id)
      setIsNewProjectModalOpen(false)
      setProjectName('')
      setProjectDesc('')
      setProjectDocenteId(null)
      setProjectEstudianteId(null)
      addToast('success', `Proyecto "${newProj.name}" creado con éxito`)
    },
    onError: (err: unknown) => {
      addToast('error', mensajeDeError(err, 'Error al crear proyecto.'))
    },
  })

  const createStoryMutation = useMutation({
    mutationFn: (data: {
      projectId: number
      title: string
      text: string
      acceptance_criteria: Array<{ description: string; order: number }>
      requirement_id: number | null
    }) =>
      storiesApi.create(data.projectId, {
        title: data.title,
        text: data.text,
        acceptance_criteria: data.acceptance_criteria,
        requirement_id: data.requirement_id,
      }),
    onSuccess: (newStory) => {
      queryClient.invalidateQueries({ queryKey: ['stories', selectedProjectId] })
      queryClient.invalidateQueries({ queryKey: ['project-matrix', selectedProjectId] })
      setSelectedStoryId(newStory.id)
      setIsNewStoryModalOpen(false)
      setStoryTitle('')
      setStoryText('')
      setStoryCriteria([])
      setStoryRequirementId(null)
      queryClient.invalidateQueries({ queryKey: ['requirements', selectedProjectId] })
      addToast('success', `Historia creada y evaluada automáticamente`)
    },
    onError: (err: unknown) => {
      addToast('error', mensajeDeError(err, 'Error al crear historia.'))
    },
  })

  const projectCriteriaMutation = useMutation({
    mutationFn: (data: { projectId: number; criteria: string[] }) =>
      projectsApi.setCriteria(data.projectId, data.criteria),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['projects'] })
      setIsProjectCriteriaOpen(false)
      addToast('success', 'Criterios generales del proyecto actualizados.')
    },
    onError: (err: unknown) => {
      addToast('error', mensajeDeError(err, 'No se pudieron guardar los criterios.'))
    },
  })

  const saveRequirementMutation = useMutation({
    mutationFn: (data: { id: number | null; projectId: number; datos: RequirementInput }) =>
      data.id
        ? requirementsApi.update(data.id, data.datos)
        : requirementsApi.create(data.projectId, data.datos),
    onSuccess: (req, vars) => {
      queryClient.invalidateQueries({ queryKey: ['requirements', selectedProjectId] })
      setReqModal(null)
      addToast(
        'success',
        vars.id ? `Requerimiento ${req.code} actualizado.` : `Requerimiento ${req.code} agregado.`
      )
    },
    onError: (err: unknown) => {
      addToast('error', mensajeDeError(err, 'No se pudo guardar el requerimiento.'))
    },
  })

  const deleteRequirementMutation = useMutation({
    mutationFn: (id: number) => requirementsApi.delete(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['requirements', selectedProjectId] })
      queryClient.invalidateQueries({ queryKey: ['stories', selectedProjectId] })
      queryClient.invalidateQueries({ queryKey: ['story', selectedStoryId] })
      addToast('success', 'Requerimiento eliminado. Sus historias quedaron sin requerimiento.')
    },
    onError: (err: unknown) => {
      addToast('error', mensajeDeError(err, 'No se pudo eliminar el requerimiento.'))
    },
  })

  const teacherCriteriaMutation = useMutation({
    mutationFn: (data: { storyId: number; criteria: string[] }) =>
      storiesApi.setTeacherCriteria(data.storyId, data.criteria),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['story', selectedStoryId] })
      queryClient.invalidateQueries({ queryKey: ['stories', selectedProjectId] })
      setIsTeacherCriteriaOpen(false)
      addToast('success', 'Criterios específicos de la historia actualizados.')
    },
    onError: (err: unknown) => {
      addToast('error', mensajeDeError(err, 'No se pudieron guardar los criterios.'))
    },
  })

  const reEvaluateMutation = useMutation({
    mutationFn: (storyId: number) => storiesApi.reEvaluate(storyId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['story', selectedStoryId] })
      queryClient.invalidateQueries({ queryKey: ['stories', selectedProjectId] })
      queryClient.invalidateQueries({ queryKey: ['story-history', selectedStoryId] })
      queryClient.invalidateQueries({ queryKey: ['story-comparison', selectedStoryId] })
      queryClient.invalidateQueries({ queryKey: ['story-duplicates', selectedStoryId] })
      queryClient.invalidateQueries({ queryKey: ['project-matrix', selectedProjectId] })
      addToast('success', 'Historia re-evaluada con éxito')
    },
    onError: (err: unknown) => {
      addToast('error', mensajeDeError(err, 'Error al re-evaluar historia.'))
    },
  })

  const updateStoryMutation = useMutation({
    mutationFn: (data: {
      storyId: number
      title: string
      text: string
      acceptance_criteria?: Array<{ description: string; order?: number }>
      requirement_id: number | null
    }) =>
      storiesApi.update(data.storyId, {
        title: data.title,
        text: data.text,
        acceptance_criteria: data.acceptance_criteria,
        requirement_id: data.requirement_id,
      }),
    // El backend reevalúa la HU al cambiar su texto o sus criterios (no hace falta otra llamada)
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['story', selectedStoryId] })
      queryClient.invalidateQueries({ queryKey: ['stories', selectedProjectId] })
      queryClient.invalidateQueries({ queryKey: ['story-history', selectedStoryId] })
      queryClient.invalidateQueries({ queryKey: ['story-comparison', selectedStoryId] })
      queryClient.invalidateQueries({ queryKey: ['story-duplicates', selectedStoryId] })
      queryClient.invalidateQueries({ queryKey: ['project-matrix', selectedProjectId] })
      queryClient.invalidateQueries({ queryKey: ['requirements', selectedProjectId] })
      setIsEditStoryModalOpen(false)
      addToast('success', 'Historia y criterios de aceptación actualizados y re-evaluados.')
    },
    onError: (err: unknown) => {
      addToast('error', mensajeDeError(err, 'Error al actualizar historia.'))
    },
  })

  const deleteStoryMutation = useMutation({
    mutationFn: (storyId: number) => storiesApi.delete(storyId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['stories', selectedProjectId] })
      queryClient.invalidateQueries({ queryKey: ['project-matrix', selectedProjectId] })
      setSelectedStoryId(null)
      addToast('success', 'Historia de usuario eliminada correctamente.')
    },
    onError: (err: unknown) => {
      addToast('error', mensajeDeError(err, 'Error al eliminar historia.'))
    },
  })

  const claimProjectMutation = useMutation({
    mutationFn: (projectId: number) => projectsApi.claim(projectId),
    onSuccess: (proyecto) => {
      queryClient.invalidateQueries({ queryKey: ['projects'] })
      addToast('success', `Ahora eres el docente de «${proyecto.name}».`)
    },
    onError: (err: unknown) => {
      addToast('error', mensajeDeError(err, 'No se pudo tomar el proyecto.'))
    },
  })

  const deleteProjectMutation = useMutation({
    mutationFn: (projectId: number) => projectsApi.delete(projectId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['projects'] })
      setSelectedProjectId(null)
      setSelectedStoryId(null)
      addToast('success', 'Proyecto eliminado correctamente.')
    },
    onError: (err: unknown) => {
      addToast('error', mensajeDeError(err, 'Error al eliminar proyecto.'))
    },
  })

  // ─── Si no está autenticado ────────────────────────────────────────────────
  if (!isAuthenticated()) {
    return (
      <div className="mx-auto w-full max-w-2xl px-4 py-16 sm:px-6">
        <h1 className="text-3xl font-extrabold tracking-[-0.02em]">Producto Backlog</h1>
        <span aria-hidden="true" className="mt-3.5 block h-[5px] w-14 rounded-[3px] bg-limon" />
        <p className="mt-4 text-[1.0625rem] leading-relaxed text-tinta-suave">
          Guarda tus historias en el backlog de tu proyecto para ver cómo mejoran entre versiones y
          recibir la valoración de tu docente. Para eso necesitas ingresar con tu cuenta.
        </p>
        <button type="button" onClick={() => openAuthModal('login')} className="boton-primario mt-6">
          Ingresar
        </button>
      </div>
    )
  }

  const activeProject = filteredProjects.find((p) => p.id === selectedProjectId)
  const esDocenteOAdmin = user?.role === 'DOCENTE' || user?.role === 'ADMIN'

  const handleOpenEditModal = () => {
    if (selectedStory) {
      setEditStoryTitle(selectedStory.title)
      setEditStoryText(selectedStory.text)
      setEditStoryRequirementId(selectedStory.requirement_id ?? null)
      setEditStoryCriteria(
        selectedStory.acceptance_criteria && selectedStory.acceptance_criteria.length > 0
          ? selectedStory.acceptance_criteria.filter((c) => !c.by_teacher).map((c) => c.description)
          : []
      )
      setIsEditStoryModalOpen(true)
    }
  }

  const abrirValoracion = (story: Story) => {
    setReviewStory(story)
    setIsReviewModalOpen(true)
  }

  return (
    <div className="mx-auto w-full max-w-[1280px] px-4 pb-16 pt-10 sm:px-6 lg:px-8">
      {/* ── Título ── */}
      <header className="flex flex-wrap items-end justify-between gap-x-8 gap-y-5">
        <div>
          <h1 className="text-[clamp(2.1rem,4.2vw,3rem)] font-extrabold leading-[1.08] tracking-[-0.02em]">
            Producto Backlog
          </h1>
          <span aria-hidden="true" className="mt-3.5 block h-[5px] w-14 rounded-[3px] bg-limon" />
          <p className="mt-4 max-w-[60ch] text-[1.1875rem] leading-relaxed text-tinta-suave">
            Cada proyecto es el backlog de un producto: los requerimientos de tu docente y las historias que los desglosan, versión tras versión.
          </p>
        </div>
        <button
          type="button"
          onClick={() => setIsNewProjectModalOpen(true)}
          className="boton-primario"
        >
          <Plus aria-hidden="true" className="h-4 w-4" />
          Nuevo proyecto
        </button>
      </header>

      <div className="mt-8 grid grid-cols-1 items-start gap-6 lg:grid-cols-12">
        {/* ── Columna 1: proyectos ── */}
        <nav aria-labelledby="titulo-proyectos" className="tarjeta p-3 lg:sticky lg:top-24 lg:col-span-3">
          <h2 id="titulo-proyectos" className="px-3 pb-2 pt-2 font-heading text-sm font-bold text-tinta-suave">
            Tus proyectos ({filteredProjects.length})
          </h2>

          {loadingProjects ? (
            <p role="status" className="flex items-center gap-2 px-3 py-3 text-tinta-suave">
              <Loader2 aria-hidden="true" className="h-4 w-4 animate-spin" /> Cargando proyectos…
            </p>
          ) : filteredProjects.length === 0 ? (
            <div className="space-y-3 px-3 pb-3 pt-1">
              <p className="text-[0.9375rem] text-tinta-suave">
                {user?.role === 'DOCENTE'
                  ? 'No tienes proyectos asignados ni pendientes de asignar.'
                  : 'Todavía no tienes proyectos. Crea el primero para guardar tus historias.'}
              </p>
              <button
                type="button"
                onClick={() => setIsNewProjectModalOpen(true)}
                className="boton-secundario w-full"
              >
                Crear un proyecto
              </button>
            </div>
          ) : (
            <ul className="max-h-[60vh] space-y-1 overflow-y-auto">
              {filteredProjects.map((proj) => {
                const isSelected = proj.id === selectedProjectId
                const esMio = user?.role === 'DOCENTE' && proj.docente_id === user.id
                return (
                  <li key={proj.id}>
                    <button
                      type="button"
                      aria-current={isSelected ? 'true' : undefined}
                      onClick={() => {
                        setSelectedProjectId(proj.id)
                        setSelectedStoryId(null)
                      }}
                      className={`flex w-full items-center gap-2 rounded-[10px] px-3 py-2.5 text-left transition-colors duration-200 ${
                        isSelected ? 'bg-hueco' : 'hover:bg-papel'
                      }`}
                    >
                      <span className="min-w-0 flex-1">
                        <span
                          className={`block truncate font-heading text-[0.9375rem] text-tinta ${
                            isSelected ? 'font-extrabold' : 'font-semibold'
                          }`}
                        >
                          {proj.name}
                        </span>
                        <span className="block truncate text-sm text-tinta-suave">
                          {proj.estudiante?.full_name ? `${proj.estudiante.full_name} · ` : ''}
                          {proj.docente
                            ? esMio
                              ? 'asignado a ti'
                              : proj.docente.full_name
                            : 'sin docente'}
                        </span>
                      </span>
                      <ChevronRight
                        aria-hidden="true"
                        className={`h-4 w-4 shrink-0 ${isSelected ? 'text-enlace' : 'text-tinta-suave'}`}
                      />
                    </button>
                  </li>
                )
              })}
            </ul>
          )}
        </nav>

        {/* ── Columna 2: el proyecto elegido ── */}
        <div className="min-w-0 space-y-6 lg:col-span-9">
          {activeProject ? (
            <>
              {/* Encabezado del proyecto */}
              <section aria-labelledby="titulo-proyecto" className="tarjeta space-y-4 p-6 sm:p-7">
                <div className="flex flex-wrap items-start justify-between gap-x-8 gap-y-4">
                  <div className="min-w-0">
                    <h2 id="titulo-proyecto" className="text-[1.65rem] font-extrabold leading-tight tracking-[-0.015em]">
                      {activeProject.name}
                    </h2>
                    {activeProject.description && (
                      <p className="mt-1.5 max-w-[65ch] text-tinta-suave">{activeProject.description}</p>
                    )}
                  </div>
                  <div className="flex flex-wrap items-center gap-2">
                    <button
                      type="button"
                      onClick={() => setIsNewStoryModalOpen(true)}
                      className="boton-primario"
                    >
                      <Plus aria-hidden="true" className="h-4 w-4" />
                      Nueva historia
                    </button>
                    <button
                      type="button"
                      onClick={() => setIsMatrixModalOpen(true)}
                      title="Compara todas las historias del proyecto para encontrar las que se repiten"
                      className="boton-secundario"
                    >
                      <Network aria-hidden="true" className="h-4 w-4" />
                      Historias parecidas
                    </button>
                  </div>
                </div>

                <div className="flex flex-wrap items-center justify-between gap-x-8 gap-y-2 border-t-tema border-linea pt-4 text-[0.9375rem] text-tinta-suave">
                  <p className="flex flex-wrap gap-x-6 gap-y-1">
                    <span>
                      Creado por{' '}
                      <strong className="font-semibold text-tinta">
                        {activeProject.owner?.full_name || `Usuario ${activeProject.owner_id}`}
                      </strong>
                    </span>
                    {activeProject.estudiante && (
                      <span>
                        Estudiante:{' '}
                        <strong className="font-semibold text-tinta">
                          {activeProject.estudiante.full_name}
                        </strong>
                      </span>
                    )}
                    <span>
                      Docente:{' '}
                      <strong className="font-semibold text-tinta">
                        {activeProject.docente?.full_name || 'sin asignar'}
                      </strong>
                    </span>
                  </p>

                  {/* Un proyecto sin docente se puede ver, pero hay que tomarlo para trabajar en él */}
                  {user?.role === 'DOCENTE' && !activeProject.docente_id && (
                    <button
                      type="button"
                      disabled={claimProjectMutation.isPending}
                      onClick={() => claimProjectMutation.mutate(activeProject.id)}
                      className="boton-secundario"
                    >
                      {claimProjectMutation.isPending && (
                        <Loader2 aria-hidden="true" className="h-4 w-4 animate-spin" />
                      )}
                      Tomar este proyecto
                    </button>
                  )}

                  {(user?.role === 'ADMIN' || activeProject.owner_id === user?.id || (user?.role === 'DOCENTE' && activeProject.docente_id === user?.id)) && (
                    <button
                      type="button"
                      disabled={deleteProjectMutation.isPending}
                      onClick={() => {
                        if (window.confirm(`¿Eliminar el proyecto «${activeProject.name}» con todas sus historias? Esta acción no se puede deshacer.`)) {
                          deleteProjectMutation.mutate(activeProject.id)
                        }
                      }}
                      className="boton-quieto -mx-3 px-3 text-arcilla hover:text-arcilla"
                    >
                      {deleteProjectMutation.isPending ? (
                        <Loader2 aria-hidden="true" className="h-4 w-4 animate-spin" />
                      ) : (
                        <Trash2 aria-hidden="true" className="h-4 w-4" />
                      )}
                      Eliminar proyecto
                    </button>
                  )}
                </div>
              </section>

              {/* Requerimientos del docente (Sprint 8): el estudiante los desglosa en historias */}
              {(() => {
                const puedeEditarReqs =
                  user?.role === 'ADMIN' ||
                  (user?.role === 'DOCENTE' &&
                    (activeProject.docente_id === user.id || activeProject.owner_id === user.id))
                const sinCubrir = requirements.filter((req) => req.stories_count === 0).length
                return (
                  <section aria-labelledby="titulo-requerimientos" className="tarjeta space-y-4 p-6 sm:p-7">
                    <div className="flex flex-wrap items-start justify-between gap-x-8 gap-y-3">
                      <div>
                        <h2 id="titulo-requerimientos" className={TITULO}>
                          Requerimientos del docente ({requirements.length})
                        </h2>
                        <p className="mt-1 max-w-[65ch] text-[0.9375rem] text-tinta-suave">
                          {puedeEditarReqs
                            ? 'Registra lo que el producto debe hacer. El estudiante desglosa cada requerimiento en historias de usuario.'
                            : 'Lo que tu docente pide para el producto. Desglosa cada requerimiento en una o varias historias de usuario.'}
                          {sinCubrir > 0 && (
                            <>
                              {' '}
                              <strong className="font-semibold text-tinta">
                                {sinCubrir === 1
                                  ? '1 requerimiento sin historias.'
                                  : `${sinCubrir} requerimientos sin historias.`}
                              </strong>
                            </>
                          )}
                        </p>
                      </div>
                      {puedeEditarReqs && (
                        <button
                          type="button"
                          onClick={() => setReqModal({ inicial: null })}
                          className="boton-secundario"
                        >
                          <Plus aria-hidden="true" className="h-4 w-4" />
                          Agregar requerimiento
                        </button>
                      )}
                    </div>
                    {requirements.length === 0 ? (
                      <p className="text-tinta-suave">
                        {puedeEditarReqs
                          ? 'Aún no has registrado requerimientos para este proyecto.'
                          : 'Tu docente todavía no ha registrado requerimientos para este proyecto.'}
                      </p>
                    ) : (
                      <ul className="divide-y divide-linea">
                        {requirements.map((req) => (
                          <li
                            key={req.id}
                            className="flex flex-wrap items-start justify-between gap-x-6 gap-y-2 py-3"
                          >
                            <div className="min-w-0 max-w-[75ch]">
                              <p className="flex flex-wrap items-center gap-x-2 gap-y-1">
                                <span className="font-mono text-sm font-bold text-enlace">{req.code}</span>
                                <span className="font-heading font-bold text-tinta">{req.title}</span>
                              </p>
                              {req.description && (
                                <p className="mt-1 text-[0.9375rem] leading-relaxed text-tinta-suave">
                                  {req.description}
                                </p>
                              )}
                              <p className="mt-1.5 flex flex-wrap gap-x-3 gap-y-1 text-sm text-tinta-suave">
                                <span>{TIPO_REQ[req.type] ?? req.type}</span>
                                <span>
                                  Prioridad {(PRIORIDAD_REQ[req.priority] ?? req.priority).toLowerCase()}
                                </span>
                                <span className={req.stories_count === 0 ? 'font-semibold text-tinta' : ''}>
                                  {req.stories_count === 0
                                    ? 'Sin historias todavía'
                                    : `${req.stories_count} ${req.stories_count === 1 ? 'historia' : 'historias'}`}
                                </span>
                              </p>
                            </div>
                            {puedeEditarReqs && (
                              <div className="flex shrink-0 gap-2">
                                <button
                                  type="button"
                                  onClick={() => setReqModal({ inicial: req })}
                                  className="boton-secundario"
                                  aria-label={`Editar ${req.code}`}
                                >
                                  <Edit3 aria-hidden="true" className="h-4 w-4" />
                                  Editar
                                </button>
                                <button
                                  type="button"
                                  onClick={() => {
                                    if (
                                      window.confirm(
                                        `¿Eliminar ${req.code}? Sus historias no se borran: quedan sin requerimiento.`
                                      )
                                    ) {
                                      deleteRequirementMutation.mutate(req.id)
                                    }
                                  }}
                                  className="p-2 text-rose-600 hover:text-rose-700"
                                  aria-label={`Eliminar ${req.code}`}
                                  title={`Eliminar ${req.code}`}
                                >
                                  <Trash2 aria-hidden="true" className="h-4 w-4" />
                                </button>
                              </div>
                            )}
                          </li>
                        ))}
                      </ul>
                    )}
                  </section>
                )
              })()}

              {/* Criterios de aceptación generales del proyecto (definidos por el docente) */}
              {(() => {
                const puedeEditarCriterios =
                  user?.role === 'ADMIN' ||
                  (user?.role === 'DOCENTE' &&
                    (activeProject.docente_id === user.id || activeProject.owner_id === user.id))
                const generales = activeProject.general_criteria || []
                if (generales.length === 0 && !puedeEditarCriterios) return null
                return (
                  <section aria-labelledby="titulo-generales" className="tarjeta space-y-3 p-6 sm:p-7">
                    <div className="flex flex-wrap items-start justify-between gap-x-8 gap-y-3">
                      <div>
                        <h2 id="titulo-generales" className={TITULO}>
                          Criterios generales del docente
                        </h2>
                        <p className="mt-1 text-[0.9375rem] text-tinta-suave">
                          Valen para todas las historias de este proyecto.
                        </p>
                      </div>
                      {puedeEditarCriterios && (
                        <button
                          type="button"
                          onClick={() => setIsProjectCriteriaOpen(true)}
                          className="boton-secundario"
                        >
                          <Edit3 aria-hidden="true" className="h-4 w-4" />
                          {generales.length > 0 ? 'Editar criterios' : 'Definir criterios'}
                        </button>
                      )}
                    </div>
                    {generales.length > 0 ? (
                      <ol className="list-decimal space-y-1.5 pl-5 marker:font-bold marker:text-tinta-suave">
                        {generales.map((c) => (
                          <li key={c.id} className="max-w-[75ch] pl-1 leading-relaxed text-tinta">
                            {c.description}
                          </li>
                        ))}
                      </ol>
                    ) : (
                      <p className="text-tinta-suave">
                        Aún no has definido criterios generales para este proyecto.
                      </p>
                    )}
                  </section>
                )
              })()}

              {/* Lista de historias */}
              <section aria-labelledby="titulo-historias" className="tarjeta p-6 sm:p-7">
                <h2 id="titulo-historias" className={TITULO}>
                  Historias ({stories.length})
                </h2>

                {loadingStories ? (
                  <p role="status" className="mt-4 flex items-center gap-2 text-tinta-suave">
                    <Loader2 aria-hidden="true" className="h-4 w-4 animate-spin" /> Cargando historias…
                  </p>
                ) : stories.length === 0 ? (
                  <div className="mt-3 space-y-4">
                    <p className="max-w-[60ch] text-tinta-suave">
                      Este proyecto todavía no tiene historias. Escribe la primera: se evalúa sola
                      al guardarla.
                    </p>
                    <button
                      type="button"
                      onClick={() => setIsNewStoryModalOpen(true)}
                      className="boton-secundario"
                    >
                      <Plus aria-hidden="true" className="h-4 w-4" />
                      Escribir la primera historia
                    </button>
                  </div>
                ) : (
                  <ul className="-mx-3 mt-3 divide-y divide-linea">
                    {stories.map((story) => {
                      const isSelected = story.id === selectedStoryId
                      const lastEv = story.last_evaluation
                      const review = story.latest_review
                      const nCriterios = story.acceptance_criteria?.length || 0
                      const editadaPorOtroRol =
                        story.last_editor &&
                        story.last_editor.id !== story.author_id &&
                        story.last_editor.role !== story.author?.role
                      return (
                        <li key={story.id}>
                          <button
                            type="button"
                            aria-current={isSelected ? 'true' : undefined}
                            onClick={() => setSelectedStoryId(story.id)}
                            className={`grid w-full grid-cols-1 gap-x-6 gap-y-2 rounded-[10px] px-3 py-4 text-left transition-colors duration-200 sm:grid-cols-[1fr_auto] ${
                              isSelected ? 'bg-hueco' : 'hover:bg-papel'
                            }`}
                          >
                            <span className="min-w-0">
                              <span className="block font-heading text-[1.0625rem] font-bold leading-snug text-tinta">
                                {story.title}
                              </span>
                              <span className="mt-1 line-clamp-2 block max-w-[70ch] text-[0.9375rem] leading-relaxed text-tinta-suave">
                                {story.text}
                              </span>
                              <span className="mt-2 flex flex-wrap items-center gap-x-3 gap-y-1.5 text-sm text-tinta-suave">
                                <RoleBadge role={story.author?.role} />
                                {editadaPorOtroRol && (
                                  <span>
                                    editada por{' '}
                                    {story.last_editor?.role === 'ESTUDIANTE' ? 'el estudiante' : 'el docente'}
                                  </span>
                                )}
                                <span>versión {story.version}</span>
                                <span>
                                  {nCriterios} {nCriterios === 1 ? 'criterio' : 'criterios'}
                                </span>
                                {story.requirement && (
                                  <span className="inline-flex items-center gap-1 font-semibold text-tinta">
                                    <ClipboardList aria-hidden="true" className="h-3.5 w-3.5" />
                                    {story.requirement.code}
                                  </span>
                                )}
                              </span>
                            </span>

                            <span className="flex flex-row flex-wrap items-center gap-x-5 gap-y-1.5 text-sm text-tinta-suave sm:flex-col sm:items-end sm:justify-center">
                              <span className="flex items-center gap-2">
                                Evaluador
                                {lastEv ? (
                                  <Chip banda={bandaDeTexto(lastEv.banda)} puntaje={lastEv.score_global} />
                                ) : (
                                  <span className="font-semibold text-tinta">sin evaluar</span>
                                )}
                              </span>
                              <span className="flex items-center gap-2">
                                Docente
                                {review ? (
                                  <Chip banda={bandaDeTexto(review.banda_experto)} puntaje={review.score_experto} />
                                ) : (
                                  <span className="font-semibold text-tinta">pendiente</span>
                                )}
                              </span>
                            </span>
                          </button>
                        </li>
                      )
                    })}
                  </ul>
                )}
              </section>

              {/* Detalle de la historia elegida */}
              {selectedStory && (
                <div className="animate-fade-in space-y-6">
                  <section aria-labelledby="titulo-historia" className="tarjeta space-y-5 p-6 sm:p-7">
                    <div>
                      <h2 id="titulo-historia" className="text-[1.65rem] font-extrabold leading-tight tracking-[-0.015em]">
                        {selectedStory.title}
                      </h2>
                      <p className="mt-2 flex flex-wrap items-center gap-x-2 gap-y-1.5 text-[0.9375rem] text-tinta-suave">
                        <span>
                          Versión {selectedStory.version} · creada el{' '}
                          {new Date(selectedStory.created_at).toLocaleDateString()} por{' '}
                          <strong className="font-semibold text-tinta">
                            {selectedStory.author?.full_name || `Usuario ${selectedStory.author_id}`}
                          </strong>
                        </span>
                        <RoleBadge role={selectedStory.author?.role} />
                        {selectedStory.requirement && (
                          <span>
                            · desglosa{' '}
                            <strong className="font-semibold text-tinta">
                              {selectedStory.requirement.code} · {selectedStory.requirement.title}
                            </strong>
                          </span>
                        )}
                        {selectedStory.last_editor && selectedStory.last_editor.id !== selectedStory.author_id && (
                          <>
                            <span>
                              · última edición de{' '}
                              <strong className="font-semibold text-tinta">
                                {selectedStory.last_editor.full_name}
                              </strong>
                            </span>
                            <RoleBadge role={selectedStory.last_editor.role} />
                          </>
                        )}
                      </p>
                    </div>

                    <p className="max-w-[70ch] text-[1.1875rem] leading-relaxed text-tinta">
                      {selectedStory.text}
                    </p>

                    {/* Acciones */}
                    <div className="flex flex-wrap items-center gap-2 border-t-tema border-linea pt-5">
                      <button type="button" onClick={handleOpenEditModal} className="boton-primario">
                        <Edit3 aria-hidden="true" className="h-4 w-4" />
                        Editar
                      </button>
                      <button
                        type="button"
                        disabled={reEvaluateMutation.isPending}
                        onClick={() => reEvaluateMutation.mutate(selectedStory.id)}
                        className="boton-secundario"
                      >
                        {reEvaluateMutation.isPending ? (
                          <Loader2 aria-hidden="true" className="h-4 w-4 animate-spin" />
                        ) : (
                          <RefreshCw aria-hidden="true" className="h-4 w-4" />
                        )}
                        Volver a evaluar
                      </button>
                      <button
                        type="button"
                        onClick={() => setIsCompareModalOpen(true)}
                        title="Compara esta versión con la anterior"
                        className="boton-secundario"
                      >
                        <TrendingUp aria-hidden="true" className="h-4 w-4" />
                        Comparar versiones
                      </button>
                      <button
                        type="button"
                        onClick={() => setIsHistoryModalOpen(true)}
                        className="boton-secundario"
                      >
                        <History aria-hidden="true" className="h-4 w-4" />
                        Historial
                      </button>

                      {(user?.role === 'ADMIN' || selectedStory.author_id === user?.id || activeProject.owner_id === user?.id || (user?.role === 'DOCENTE' && activeProject.docente_id === user?.id)) && (
                        <button
                          type="button"
                          disabled={deleteStoryMutation.isPending}
                          onClick={() => {
                            if (window.confirm(`¿Eliminar la historia «${selectedStory.title}»? Esta acción no se puede deshacer.`)) {
                              deleteStoryMutation.mutate(selectedStory.id)
                            }
                          }}
                          className="boton-quieto ml-auto px-3 text-arcilla hover:text-arcilla"
                        >
                          {deleteStoryMutation.isPending ? (
                            <Loader2 aria-hidden="true" className="h-4 w-4 animate-spin" />
                          ) : (
                            <Trash2 aria-hidden="true" className="h-4 w-4" />
                          )}
                          Eliminar
                        </button>
                      )}
                    </div>

                    {/* Criterios de aceptación */}
                    {(() => {
                      const criterios = selectedStory.acceptance_criteria || []
                      if (criterios.length === 0 && !esDocenteOAdmin) return null
                      return (
                        <div className="border-t-tema border-linea pt-5">
                          <div className="flex flex-wrap items-center justify-between gap-x-8 gap-y-3">
                            <h3 className="font-heading text-lg font-extrabold">
                              Criterios de aceptación ({criterios.length})
                            </h3>
                            {esDocenteOAdmin && (
                              <button
                                type="button"
                                onClick={() => setIsTeacherCriteriaOpen(true)}
                                className="boton-secundario"
                              >
                                <Plus aria-hidden="true" className="h-4 w-4" />
                                Criterios del docente
                              </button>
                            )}
                          </div>
                          {criterios.length === 0 ? (
                            <p className="mt-2 text-tinta-suave">Esta historia no tiene criterios todavía.</p>
                          ) : (
                            <ol className="mt-3 space-y-2">
                              {criterios.map((c, i) => (
                                <li
                                  key={c.id || i}
                                  className="flex flex-wrap items-start gap-x-3 gap-y-1.5 rounded-[10px] bg-papel px-4 py-3"
                                >
                                  <span className="font-heading font-bold tabular-nums text-tinta-suave">{i + 1}.</span>
                                  <span className="min-w-0 flex-1 basis-64 leading-relaxed text-tinta">
                                    {c.description}
                                  </span>
                                  {c.by_teacher && <RoleBadge role="DOCENTE" label="Del docente" />}
                                </li>
                              ))}
                            </ol>
                          )}
                        </div>
                      )
                    })()}
                  </section>

                  {/* Valoración del docente */}
                  <section aria-labelledby="titulo-valoracion" className="tarjeta space-y-4 p-6 sm:p-7">
                    <div className="flex flex-wrap items-start justify-between gap-x-8 gap-y-3">
                      <div>
                        <h2 id="titulo-valoracion" className={TITULO}>
                          Valoración del docente
                        </h2>
                        <p className="mt-1 text-[0.9375rem] text-tinta-suave">
                          Es la nota oficial; la del evaluador automático es una guía.
                        </p>
                      </div>
                      {esDocenteOAdmin && (
                        <button
                          type="button"
                          onClick={() => abrirValoracion(selectedStory)}
                          className={selectedStory.latest_review ? 'boton-secundario' : 'boton-primario'}
                        >
                          <GraduationCap aria-hidden="true" className="h-4 w-4" />
                          {selectedStory.latest_review ? 'Editar valoración' : 'Valorar esta historia'}
                        </button>
                      )}
                    </div>

                    {selectedStory.latest_review ? (
                      <>
                        <div className="flex flex-wrap items-center gap-x-4 gap-y-2">
                          <b className="font-heading text-[3rem] font-extrabold leading-none tracking-[-0.02em] lining-nums tabular-nums text-tinta">
                            {selectedStory.latest_review.score_experto.toFixed(0)}
                          </b>
                          <span className="text-tinta-suave">de 100 puntos</span>
                          <Chip banda={bandaDeTexto(selectedStory.latest_review.banda_experto)} />
                        </div>
                        <p className="text-[0.9375rem] text-tinta-suave">
                          Valorada por{' '}
                          <strong className="font-semibold text-tinta">
                            {selectedStory.latest_review.evaluator_name || 'el docente'}
                          </strong>{' '}
                          el{' '}
                          {new Date(
                            selectedStory.latest_review.updated_at || selectedStory.latest_review.created_at
                          ).toLocaleDateString()}
                        </p>

                        {selectedStory.latest_review.comentarios ? (
                          <blockquote className="max-w-[70ch] whitespace-pre-wrap rounded-[10px] bg-papel px-4 py-3.5 leading-relaxed text-tinta">
                            {selectedStory.latest_review.comentarios}
                          </blockquote>
                        ) : (
                          <p className="text-tinta-suave">El docente no dejó comentarios.</p>
                        )}

                        {selectedStory.latest_review.scores_dimensiones && (
                          <dl className="grid grid-cols-2 gap-x-6 gap-y-4 border-t-tema border-linea pt-4 sm:grid-cols-5">
                            {Object.entries(DIMENSIONES).map(([key, label]) => (
                              <div key={key}>
                                <dt className="text-sm text-tinta-suave">{label}</dt>
                                <dd className="font-heading text-xl font-extrabold lining-nums tabular-nums text-tinta">
                                  {selectedStory.latest_review?.scores_dimensiones?.[key] ?? 0}
                                </dd>
                              </div>
                            ))}
                          </dl>
                        )}
                      </>
                    ) : (
                      <p className="max-w-[65ch] text-tinta-suave">
                        {esDocenteOAdmin
                          ? 'Todavía no has valorado esta historia.'
                          : 'Tu docente todavía no ha valorado esta historia. Mientras tanto, guíate por lo que encontró el evaluador.'}
                      </p>
                    )}
                  </section>

                  {/* Historias parecidas dentro del proyecto */}
                  <section aria-labelledby="titulo-parecidas" className="tarjeta space-y-3 p-6 sm:p-7">
                    <div className="flex flex-wrap items-baseline justify-between gap-x-8 gap-y-1">
                      <h2 id="titulo-parecidas" className={TITULO}>
                        ¿Se parece a otra historia?
                      </h2>
                      {storyDuplicates && storyDuplicates.duplicates_found_count > 0 && (
                        <span className="inline-flex items-center gap-1.5 font-heading text-sm font-bold text-arcilla">
                          <AlertTriangle aria-hidden="true" className="h-4 w-4" />
                          {storyDuplicates.duplicates_found_count === 1
                            ? '1 posible duplicado'
                            : `${storyDuplicates.duplicates_found_count} posibles duplicados`}
                        </span>
                      )}
                    </div>

                    {loadingDuplicates ? (
                      <p role="status" className="flex items-center gap-2 text-tinta-suave">
                        <Loader2 aria-hidden="true" className="h-4 w-4 animate-spin" /> Comparando con
                        las demás historias del proyecto…
                      </p>
                    ) : storyDuplicates && storyDuplicates.matches.length > 0 ? (
                      <ul className="divide-y divide-linea">
                        {storyDuplicates.matches.map((match, idx) => (
                          <li
                            key={match.story_id || idx}
                            className="grid grid-cols-1 gap-x-6 gap-y-2 py-4 sm:grid-cols-[1fr_auto]"
                          >
                            <div className="min-w-0">
                              <p className="flex flex-wrap items-center gap-x-3 gap-y-1">
                                <span className="font-heading text-[1.0625rem] font-bold text-tinta">
                                  {match.title}
                                </span>
                                <span
                                  className={`inline-flex items-center gap-1.5 rounded-full border-tema border-current px-2.5 py-0.5 font-heading text-[0.8125rem] font-bold ${
                                    match.es_duplicado ? 'bg-arcilla-fondo text-arcilla' : 'bg-hueco text-tinta'
                                  }`}
                                >
                                  {match.es_duplicado && (
                                    <AlertTriangle aria-hidden="true" className="h-3.5 w-3.5" />
                                  )}
                                  {match.clasificacion.replace(/_/g, ' ').toLowerCase()}
                                </span>
                              </p>
                              <p className="mt-1 line-clamp-2 max-w-[70ch] text-[0.9375rem] leading-relaxed text-tinta-suave">
                                {match.text}
                              </p>
                              <p className="mt-1 max-w-[70ch] text-[0.9375rem] text-tinta-suave">
                                {match.diagnostico}
                              </p>
                            </div>
                            <div className="flex items-center gap-4 sm:flex-col sm:items-end sm:justify-center sm:gap-2">
                              <span className="text-sm text-tinta-suave">
                                <b className="font-heading text-xl font-extrabold lining-nums tabular-nums text-tinta">
                                  {match.porcentaje.toFixed(0)}%
                                </b>{' '}
                                de parecido
                              </span>
                              {match.story_id && (
                                <button
                                  type="button"
                                  onClick={() => setSelectedStoryId(match.story_id)}
                                  className="boton-secundario min-h-[40px] px-4 text-sm"
                                >
                                  Ver historia
                                </button>
                              )}
                            </div>
                          </li>
                        ))}
                      </ul>
                    ) : (
                      <p className="flex items-start gap-2 text-tinta">
                        <CheckCircle2 aria-hidden="true" className="mt-1 h-4 w-4 shrink-0 text-oliva" />
                        No se parece a ninguna otra historia de este proyecto.
                      </p>
                    )}
                  </section>

                  {/* Lo que encontró el evaluador automático */}
                  <section aria-labelledby="titulo-diagnostico" className="space-y-4">
                    <h2 id="titulo-diagnostico" className={`${TITULO} px-1 pt-2`}>
                      Lo que encontró el evaluador
                    </h2>
                    {selectedStory.last_evaluation ? (
                      <EvaluationDashboard
                        result={selectedStory.last_evaluation}
                        onApplySuggestion={(suggestedText) => {
                          setEditStoryTitle(selectedStory.title)
                          setEditStoryText(suggestedText)
                          setIsEditStoryModalOpen(true)
                          addToast('info', 'Puse la sugerencia en el editor. Guarda la nueva versión para actualizarla.')
                        }}
                      />
                    ) : (
                      <div className="tarjeta space-y-4 p-6 sm:p-7">
                        <p className="text-tinta-suave">Esta historia todavía no se ha evaluado.</p>
                        <button
                          type="button"
                          onClick={() => reEvaluateMutation.mutate(selectedStory.id)}
                          className="boton-primario"
                        >
                          Evaluar ahora
                        </button>
                      </div>
                    )}
                  </section>
                </div>
              )}
            </>
          ) : (
            <div className="tarjeta p-6 sm:p-7">
              <p className="font-heading text-[1.35rem] font-extrabold">
                {filteredProjects.length === 0 ? 'Empieza por crear un proyecto.' : 'Elige un proyecto de la lista.'}
              </p>
              <p className="mt-2 max-w-[60ch] text-tinta-suave">
                Un proyecto agrupa las historias de un mismo sistema, para revisarlas juntas y
                detectar las que se repiten.
              </p>
            </div>
          )}
        </div>
      </div>

      {/* ─── MODAL: Nuevo Proyecto ────────────────────────────────────────── */}
      {isNewProjectModalOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-velo backdrop-blur-sm animate-fade-in">
          <div className="relative w-full max-w-md bg-uts-blanco border border-uts-arena rounded-2xl shadow-2xl p-6 animate-fade-in-up font-sans">
            <button
              onClick={() => setIsNewProjectModalOpen(false)}
              className="absolute top-4 right-4 text-uts-gris hover:text-uts-tinta"
            >
              <X className="w-5 h-5" />
            </button>

            <h3 className="text-lg font-bold font-heading text-uts-tinta mb-1">Crear Nuevo Proyecto UTS</h3>
            <p className="text-xs text-uts-gris mb-4">
              Ingresa los datos del módulo, sistema o proyecto de grado
            </p>

            <form
              onSubmit={(e) => {
                e.preventDefault()
                createProjectMutation.mutate({
                  name: projectName,
                  description: projectDesc || undefined,
                  docente_id: projectDocenteId || undefined,
                  estudiante_id: projectEstudianteId || undefined,
                })
              }}
              className="space-y-4"
            >
              <div>
                <label className="text-xs font-bold font-heading text-uts-tinta block mb-1">Nombre del Proyecto</label>
                <input
                  type="text"
                  required
                  placeholder="Ej. Sistema de Matrícula UTS 2026"
                  value={projectName}
                  onChange={(e) => setProjectName(e.target.value)}
                  className="w-full px-3.5 py-2.5 bg-uts-papel border border-uts-arena rounded-xl text-xs text-uts-tinta placeholder-uts-gris focus:outline-none focus:border-uts-verde-escudo focus:ring-1 focus:ring-uts-verde-escudo"
                />
              </div>

              <div>
                <label className="text-xs font-bold font-heading text-uts-tinta block mb-1">Descripción (Opcional)</label>
                <textarea
                  rows={2}
                  placeholder="Objetivos o alcance del proyecto..."
                  value={projectDesc}
                  onChange={(e) => setProjectDesc(e.target.value)}
                  className="w-full px-3.5 py-2.5 bg-uts-papel border border-uts-arena rounded-xl text-xs text-uts-tinta placeholder-uts-gris focus:outline-none focus:border-uts-verde-escudo focus:ring-1 focus:ring-uts-verde-escudo"
                />
              </div>

              {/* Estudiante: el docente se asigna automáticamente */}
              {user?.role === 'ESTUDIANTE' && (
                <p className="text-[11px] text-uts-gris flex items-center gap-1.5">
                  <GraduationCap className="w-3.5 h-3.5 text-uts-verde-escudo" />
                  El docente evaluador se asigna automáticamente al crear el proyecto.
                </p>
              )}

              {/* Si es docente o admin: Asignar a Estudiante */}
              {(user?.role === 'DOCENTE' || user?.role === 'ADMIN') && (
                <div>
                  <label className="text-xs font-bold font-heading text-uts-tinta flex items-center gap-1.5 mb-1">
                    <UserCheck className="w-3.5 h-3.5 text-uts-verde-escudo" />
                    Asignar a Estudiante Responsable (Opcional)
                  </label>
                  <select
                    value={projectEstudianteId || ''}
                    onChange={(e) => setProjectEstudianteId(e.target.value ? Number(e.target.value) : null)}
                    className="w-full px-3.5 py-2 bg-uts-papel border border-uts-arena rounded-xl text-xs text-uts-tinta focus:outline-none focus:border-uts-verde-escudo"
                  >
                    <option value="">-- Sin asignar a estudiante específico --</option>
                    {estudiantes.map((est) => (
                      <option key={est.id} value={est.id}>
                        {est.full_name} ({est.email})
                      </option>
                    ))}
                  </select>
                  <p className="text-[11px] text-uts-gris mt-1">
                    El estudiante seleccionado tendrá acceso inmediato a este proyecto y su backlog.
                  </p>
                </div>
              )}

              <div className="flex justify-end gap-2 pt-2 border-t border-uts-arena">
                <button
                  type="button"
                  onClick={() => setIsNewProjectModalOpen(false)}
                  className="px-4 py-2 rounded-lg text-xs font-semibold text-uts-gris hover:text-uts-tinta hover:bg-uts-arena/40 transition-colors"
                >
                  Cancelar
                </button>
                <button
                  type="submit"
                  disabled={createProjectMutation.isPending}
                  className="btn-primary text-xs px-4 py-2 flex items-center gap-1.5 rounded-lg shadow-sm"
                >
                  {createProjectMutation.isPending && (
                    <Loader2 className="w-3.5 h-3.5 animate-spin text-enlace" />
                  )}
                  <span>Crear Proyecto</span>
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* ─── MODAL: Nueva Historia de Usuario ─────────────────────────────── */}
      {reqModal && selectedProjectId && (
        <RequirementModal
          inicial={reqModal.inicial}
          isSaving={saveRequirementMutation.isPending}
          onClose={() => setReqModal(null)}
          onSave={(datos) =>
            saveRequirementMutation.mutate({
              id: reqModal.inicial?.id ?? null,
              projectId: selectedProjectId,
              datos,
            })
          }
        />
      )}

      {isNewStoryModalOpen && selectedProjectId && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-velo backdrop-blur-sm animate-fade-in">
          <div className="relative w-full max-w-2xl bg-uts-blanco border border-uts-arena rounded-2xl shadow-2xl p-6 max-h-[90vh] overflow-y-auto animate-fade-in-up font-sans">
            <button
              onClick={() => setIsNewStoryModalOpen(false)}
              className="absolute top-4 right-4 text-uts-gris hover:text-uts-tinta"
            >
              <X className="w-5 h-5" />
            </button>

            <h3 className="text-lg font-bold font-heading text-uts-tinta mb-1">
              Nueva Historia de Usuario en {activeProject?.name}
            </h3>
            <p className="text-xs text-uts-gris mb-4">
              Al guardarla, el motor NLP la evaluará automáticamente y guardará el score INVEST y los hallazgos según los estándares UTS.
            </p>

            <form
              onSubmit={(e) => {
                e.preventDefault()
                const formattedCriteria = storyCriteria
                  .filter((c) => c.trim())
                  .map((c, i) => ({ description: c.trim(), order: i + 1 }))

                createStoryMutation.mutate({
                  projectId: selectedProjectId,
                  title: storyTitle,
                  text: storyText,
                  acceptance_criteria: formattedCriteria,
                  requirement_id: storyRequirementId,
                })
              }}
              className="space-y-4"
            >
              <div>
                <label htmlFor="nueva-hu-requerimiento" className="text-xs font-bold font-heading text-uts-tinta block mb-1">
                  Requerimiento que desglosa <span className="font-normal text-uts-gris">(opcional)</span>
                </label>
                <select
                  id="nueva-hu-requerimiento"
                  value={storyRequirementId ?? ''}
                  onChange={(e) => setStoryRequirementId(e.target.value ? Number(e.target.value) : null)}
                  className={SELECT_REQ}
                >
                  <option value="">Sin requerimiento</option>
                  {requirements.map((req) => (
                    <option key={req.id} value={req.id}>
                      {req.code} · {req.title}
                    </option>
                  ))}
                </select>
              </div>

              <div>
                <label className="text-xs font-bold font-heading text-uts-tinta block mb-1">Título Corto</label>
                <input
                  type="text"
                  required
                  placeholder="Ej. Consulta de calificaciones por semestre"
                  value={storyTitle}
                  onChange={(e) => setStoryTitle(e.target.value)}
                  className="w-full px-3.5 py-2.5 bg-uts-papel border border-uts-arena rounded-xl text-xs text-uts-tinta placeholder-uts-gris focus:outline-none focus:border-uts-verde-escudo focus:ring-1 focus:ring-uts-verde-escudo"
                />
              </div>

              <div>
                <label className="text-xs font-bold font-heading text-uts-tinta block mb-1">Texto de la Historia</label>
                <textarea
                  rows={4}
                  required
                  placeholder="Como [rol], quiero [acción], para [beneficio]."
                  value={storyText}
                  onChange={(e) => setStoryText(e.target.value)}
                  className="w-full px-3.5 py-2.5 bg-uts-papel border border-uts-arena rounded-xl text-xs text-uts-tinta placeholder-uts-gris focus:outline-none focus:border-uts-verde-escudo focus:ring-1 focus:ring-uts-verde-escudo font-mono"
                />
              </div>

              {/* Criterios de aceptación */}
              <div className="p-4 rounded-xl bg-uts-papel border border-uts-arena space-y-3">
                <div className="flex items-center justify-between">
                  <div>
                    <span className="text-xs font-bold font-heading text-uts-tinta block">
                      Criterios de Aceptación (Gherkin BDD)
                    </span>
                    <span className="text-[11px] text-uts-gris">
                      Dado que [contexto], cuando [evento], entonces [resultado].
                    </span>
                  </div>
                  <button
                    type="button"
                    onClick={() => setStoryCriteria([...storyCriteria, ''])}
                    className="px-3 py-1.5 rounded-lg bg-uts-blanco hover:bg-uts-papel border border-uts-arena text-uts-verde-escudo font-bold text-xs flex items-center gap-1.5 transition-colors shadow-sm"
                  >
                    <Plus className="w-3.5 h-3.5" />
                    <span>Agregar Criterio</span>
                  </button>
                </div>

                {storyCriteria.map((c, idx) => (
                  <div key={idx} className="flex items-center gap-2">
                    <span className="text-xs font-mono text-uts-verde-escudo font-bold w-6 text-center">
                      {idx + 1}.
                    </span>
                    <input
                      type="text"
                      value={c}
                      onChange={(e) => {
                        const next = [...storyCriteria]
                        next[idx] = e.target.value
                        setStoryCriteria(next)
                      }}
                      placeholder="Dado que inicio sesión, cuando..., entonces..."
                      className="flex-1 px-3 py-2 bg-uts-blanco border border-uts-arena rounded-lg text-xs text-uts-tinta placeholder-uts-gris focus:outline-none focus:border-uts-verde-escudo"
                    />
                    <button
                      type="button"
                      onClick={() => setStoryCriteria(storyCriteria.filter((_, i) => i !== idx))}
                      className="p-2 text-uts-gris hover:text-rose-400 rounded-lg hover:bg-rose-950/30 transition-colors"
                    >
                      <Trash2 className="w-4 h-4" />
                    </button>
                  </div>
                ))}
              </div>

              <div className="flex justify-end gap-2 pt-2 border-t border-uts-arena">
                <button
                  type="button"
                  onClick={() => setIsNewStoryModalOpen(false)}
                  className="px-4 py-2 rounded-lg text-xs font-semibold text-uts-gris hover:text-uts-tinta hover:bg-uts-arena/40 transition-colors"
                >
                  Cancelar
                </button>
                <button
                  type="submit"
                  disabled={createStoryMutation.isPending}
                  className="btn-primary text-xs px-5 py-2 flex items-center gap-2 rounded-lg shadow-sm"
                >
                  {createStoryMutation.isPending && (
                    <Loader2 className="w-3.5 h-3.5 animate-spin text-enlace" />
                  )}
                  <Sparkles className="w-3.5 h-3.5 text-enlace" />
                  <span>Guardar y Evaluar</span>
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {isProjectCriteriaOpen && activeProject && (
        <CriteriaEditorModal
          title="Criterios de aceptación generales"
          description="Se muestran a todo el equipo y aplican a todas las historias de este proyecto."
          initial={(activeProject.general_criteria || []).map((c) => c.description)}
          isSaving={projectCriteriaMutation.isPending}
          onClose={() => setIsProjectCriteriaOpen(false)}
          onSave={(criteria) =>
            projectCriteriaMutation.mutate({ projectId: activeProject.id, criteria })
          }
        />
      )}

      {isTeacherCriteriaOpen && selectedStory && (
        <CriteriaEditorModal
          title="Criterios específicos para esta historia"
          description="Los estudiantes los verán marcados como del docente y no podrán editarlos."
          initial={(selectedStory.acceptance_criteria || [])
            .filter((c) => c.by_teacher)
            .map((c) => c.description)}
          isSaving={teacherCriteriaMutation.isPending}
          onClose={() => setIsTeacherCriteriaOpen(false)}
          onSave={(criteria) =>
            teacherCriteriaMutation.mutate({ storyId: selectedStory.id, criteria })
          }
        />
      )}

      {/* ─── MODAL: Editar Historia de Usuario ────────────────────────────── */}
      {isEditStoryModalOpen && selectedStory && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-velo backdrop-blur-sm animate-fade-in font-sans">
          <div className="relative w-full max-w-xl bg-uts-blanco border border-uts-arena rounded-2xl shadow-2xl p-6 max-h-[85vh] overflow-y-auto animate-fade-in-up">
            <button
              onClick={() => setIsEditStoryModalOpen(false)}
              className="absolute top-4 right-4 text-uts-gris hover:text-uts-tinta"
            >
              <X className="w-5 h-5" />
            </button>

            <h3 className="text-lg font-bold font-heading text-uts-tinta mb-1">
              Editar Historia (Incrementará a v{selectedStory.version + 1})
            </h3>
            <p className="text-xs text-uts-gris mb-4">
              Al guardar una nueva redacción, se incrementa la versión para mantener la trazabilidad académica.
            </p>

            <form
              onSubmit={(e) => {
                e.preventDefault()
                const cleanedCriteria = editStoryCriteria
                  .map((c) => c.trim())
                  .filter((c) => c.length > 0)
                  .map((desc, i) => ({ description: desc, order: i + 1 }))

                updateStoryMutation.mutate({
                  storyId: selectedStory.id,
                  title: editStoryTitle,
                  text: editStoryText,
                  acceptance_criteria: cleanedCriteria,
                  requirement_id: editStoryRequirementId,
                })
              }}
              className="space-y-4"
            >
              <div>
                <label htmlFor="editar-hu-requerimiento" className="text-xs font-bold font-heading text-uts-tinta block mb-1">
                  Requerimiento que desglosa <span className="font-normal text-uts-gris">(opcional)</span>
                </label>
                <select
                  id="editar-hu-requerimiento"
                  value={editStoryRequirementId ?? ''}
                  onChange={(e) => setEditStoryRequirementId(e.target.value ? Number(e.target.value) : null)}
                  className={SELECT_REQ}
                >
                  <option value="">Sin requerimiento</option>
                  {requirements.map((req) => (
                    <option key={req.id} value={req.id}>
                      {req.code} · {req.title}
                    </option>
                  ))}
                </select>
              </div>

              <div>
                <label className="text-xs font-bold font-heading text-uts-tinta block mb-1">Título</label>
                <input
                  type="text"
                  required
                  value={editStoryTitle}
                  onChange={(e) => setEditStoryTitle(e.target.value)}
                  className="w-full px-3.5 py-2.5 bg-uts-papel border border-uts-arena rounded-xl text-xs text-uts-tinta focus:outline-none focus:border-uts-verde-escudo"
                />
              </div>

              <div>
                <label className="text-xs font-bold font-heading text-uts-tinta block mb-1">Texto de la Historia</label>
                <textarea
                  rows={5}
                  required
                  value={editStoryText}
                  onChange={(e) => setEditStoryText(e.target.value)}
                  className="w-full px-3.5 py-2.5 bg-uts-papel border border-uts-arena rounded-xl text-xs text-uts-tinta focus:outline-none focus:border-uts-verde-escudo font-mono"
                />
              </div>

              {/* Criterios de Aceptación en Edición */}
              <div className="space-y-3 pt-2 border-t border-uts-arena">
                <div className="flex items-center justify-between">
                  <div>
                    <span className="text-xs font-bold font-heading text-uts-tinta block">
                      Criterios de Aceptación (Gherkin BDD)
                    </span>
                    <span className="text-[11px] text-uts-gris">
                      Dado que [contexto], cuando [evento], entonces [resultado].
                    </span>
                  </div>
                  <button
                    type="button"
                    onClick={() => setEditStoryCriteria([...editStoryCriteria, ''])}
                    className="px-3 py-1.5 rounded-lg bg-uts-papel hover:bg-uts-arena/50 border border-uts-arena text-uts-verde-escudo font-bold text-xs flex items-center gap-1.5 transition-colors shadow-sm"
                  >
                    <Plus className="w-3.5 h-3.5" />
                    <span>Agregar Criterio</span>
                  </button>
                </div>

                {editStoryCriteria.map((c, idx) => (
                  <div key={idx} className="flex items-center gap-2">
                    <span className="text-xs font-mono text-uts-verde-escudo font-bold w-6 text-center">
                      {idx + 1}.
                    </span>
                    <input
                      type="text"
                      value={c}
                      onChange={(e) => {
                        const next = [...editStoryCriteria]
                        next[idx] = e.target.value
                        setEditStoryCriteria(next)
                      }}
                      placeholder="Dado que inicio sesión, cuando..., entonces..."
                      className="flex-1 px-3 py-2 bg-uts-papel border border-uts-arena rounded-lg text-xs text-uts-tinta placeholder-uts-gris focus:outline-none focus:border-uts-verde-escudo"
                    />
                    <button
                      type="button"
                      onClick={() => setEditStoryCriteria(editStoryCriteria.filter((_, i) => i !== idx))}
                      className="p-2 text-uts-gris hover:text-rose-500 rounded-lg hover:bg-rose-50 transition-colors"
                      title="Eliminar criterio"
                    >
                      <Trash2 className="w-4 h-4" />
                    </button>
                  </div>
                ))}
              </div>

              <div className="flex justify-end gap-2 pt-2 border-t border-uts-arena">
                <button
                  type="button"
                  onClick={() => setIsEditStoryModalOpen(false)}
                  className="px-4 py-2 rounded-lg text-xs font-semibold text-uts-gris hover:text-uts-tinta hover:bg-uts-arena/40 transition-colors"
                >
                  Cancelar
                </button>
                <button
                  type="submit"
                  disabled={updateStoryMutation.isPending}
                  className="btn-primary text-xs px-4 py-2 flex items-center gap-1.5 rounded-lg shadow-sm"
                >
                  {updateStoryMutation.isPending && (
                    <Loader2 className="w-3.5 h-3.5 animate-spin text-enlace" />
                  )}
                  <span>Guardar Nueva Versión</span>
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* ─── MODAL: Historial de Evaluaciones ─────────────────────────────── */}
      {isHistoryModalOpen && selectedStory && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-velo backdrop-blur-sm animate-fade-in font-sans">
          <div className="relative w-full max-w-2xl bg-uts-blanco border border-uts-arena rounded-2xl shadow-2xl p-6 max-h-[85vh] overflow-y-auto animate-fade-in-up">
            <button
              onClick={() => setIsHistoryModalOpen(false)}
              className="absolute top-4 right-4 text-uts-gris hover:text-uts-tinta"
            >
              <X className="w-5 h-5" />
            </button>

            <h3 className="text-lg font-bold font-heading text-uts-tinta mb-1 flex items-center gap-2">
              <History className="w-5 h-5 text-uts-verde-escudo" />
              <span>Historial de Evaluaciones Académicas</span>
            </h3>
            <p className="text-xs text-uts-gris mb-4">
              Evolución de calidad para "{selectedStory.title}" · Unidades Tecnológicas de Santander
            </p>

            {loadingHistory ? (
              <div className="p-8 text-center text-uts-gris">
                <Loader2 className="w-6 h-6 animate-spin mx-auto mb-2 text-uts-verde-escudo" />
                <span className="text-xs">Cargando historial...</span>
              </div>
            ) : storyHistory.length === 0 ? (
              <div className="p-8 text-center text-uts-gris text-xs bg-uts-papel rounded-xl border border-uts-arena">
                No hay evaluaciones registradas en el historial.
              </div>
            ) : (
              <div className="space-y-3">
                {storyHistory.map((hist, index) => (
                  <div
                    key={hist.id || index}
                    className="p-4 rounded-xl bg-uts-papel border border-uts-arena flex flex-col sm:flex-row sm:items-center justify-between gap-3 shadow-sm"
                  >
                    <div>
                      <div className="flex items-center gap-2 mb-1">
                        <span className="text-xs font-bold font-heading text-uts-tinta">
                          Evaluación #{storyHistory.length - index}
                        </span>
                        <span
                          className={`badge text-xs ${
                            hist.banda === 'Aprobada'
                              ? 'badge-approved'
                              : hist.banda === 'Requiere revisión'
                              ? 'badge-review'
                              : 'badge-rejected'
                          }`}
                        >
                          {hist.icono_banda} {hist.banda}
                        </span>
                      </div>
                      <span className="text-[11px] text-uts-gris">
                        Fecha: {hist.evaluated_at ? new Date(hist.evaluated_at).toLocaleString() : 'Reciente'} · Rúbrica v{hist.rubrica_version}
                      </span>
                    </div>

                    <div className="text-right sm:border-l sm:border-uts-arena sm:pl-4">
                      <span className="text-2xl font-black text-uts-verde-escudo font-heading">
                        {hist.score_global.toFixed(1)}
                      </span>
                      <span className="text-[10px] uppercase font-bold text-uts-gris block font-heading">
                        / 100 pts
                      </span>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      )}

      {/* ─── MODAL: Comparación de Evolución de Versiones (Sprint 4) ───────── */}
      {isCompareModalOpen && selectedStory && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-velo backdrop-blur-sm animate-fade-in font-sans">
          <div className="relative w-full max-w-3xl bg-uts-blanco border border-uts-arena rounded-3xl shadow-2xl p-6 sm:p-8 max-h-[88vh] overflow-y-auto animate-fade-in-up space-y-6">
            <button
              onClick={() => setIsCompareModalOpen(false)}
              className="absolute top-5 right-5 text-uts-gris hover:text-uts-tinta p-1 rounded-lg hover:bg-uts-papel transition-colors"
            >
              <X className="w-5 h-5" />
            </button>

            {/* Encabezado */}
            <div>
              <div className="flex items-center gap-2 mb-1.5">
                <span className="uts-badge-acreditacion text-xs flex items-center gap-1.5">
                  <TrendingUp className="w-3.5 h-3.5" /> Sprint 4 · Trazabilidad de Versiones
                </span>
              </div>
              <h3 className="text-xl font-bold font-heading text-uts-tinta flex items-center gap-2">
                <span>Evolución de Calidad</span>
                <span className="text-sm font-normal text-uts-gris">
                  · "{selectedStory.title}"
                </span>
              </h3>
              <p className="text-xs text-uts-gris mt-1 font-sans">
                Análisis comparativo de score, hallazgos resueltos y deltas por dimensión entre evaluaciones sucesivas · UTS.
              </p>
            </div>

            {loadingComparison ? (
              <div className="p-12 text-center text-uts-gris space-y-3">
                <Loader2 className="w-8 h-8 animate-spin mx-auto text-uts-verde-escudo" />
                <p className="text-xs font-sans">Calculando comparativa de evolución...</p>
              </div>
            ) : comparisonError || !comparisonData ? (
              <div className="card p-8 text-center bg-uts-papel border border-dashed border-uts-arena space-y-3 shadow-sm">
                <AlertTriangle className="w-10 h-10 text-amber-400 mx-auto" />
                <h4 className="text-sm font-bold font-heading text-uts-tinta">
                  Se requieren al menos 2 evaluaciones
                </h4>
                <p className="text-xs text-uts-gris max-w-md mx-auto leading-relaxed font-sans">
                  Para contrastar la evolución de calidad, la historia debe contar con una evaluación previa y una actual.
                  Realiza un cambio en la redacción o criterios y presiona <strong>"Re-evaluar"</strong> para generar el comparativo.
                </p>
                <button
                  onClick={() => setIsCompareModalOpen(false)}
                  className="px-4 py-2 rounded-lg bg-uts-blanco hover:bg-uts-papel border border-uts-arena text-uts-tinta text-xs font-semibold mt-2 shadow-sm"
                >
                  Cerrar
                </button>
              </div>
            ) : (
              <div className="space-y-6">
                {/* 1. Tarjetas de Score Comparativo */}
                <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
                  {/* Previo */}
                  <div className="p-4 rounded-2xl bg-uts-papel border border-uts-arena space-y-1 shadow-sm">
                    <span className="text-[10px] font-bold uppercase tracking-wider text-uts-gris block font-heading">
                      Evaluación Previa
                    </span>
                    <div className="text-2xl font-black text-uts-tinta font-heading">
                      {comparisonData.score_anterior.toFixed(1)}{' '}
                      <span className="text-xs font-normal text-uts-gris">/ 100</span>
                    </div>
                    <span className="badge bg-uts-blanco text-uts-gris border border-uts-arena text-[10px]">
                      {comparisonData.banda_anterior}
                    </span>
                  </div>

                  {/* Delta Central */}
                  <div
                    className={`p-4 rounded-2xl border flex flex-col justify-between shadow-sm ${
                      comparisonData.delta_score >= 0
                        ? 'bg-oliva-fondo border-oliva text-oliva'
                        : 'bg-arcilla-fondo border-arcilla text-arcilla'
                    }`}
                  >
                    <span className="text-[10px] font-bold uppercase tracking-wider block opacity-75 font-heading">
                      Delta Global
                    </span>
                    <div className="flex items-center gap-1.5 my-0.5">
                      {comparisonData.delta_score >= 0 ? (
                        <ArrowUpRight className="w-6 h-6 shrink-0 text-emerald-400" />
                      ) : (
                        <ArrowDownRight className="w-6 h-6 shrink-0 text-rose-400" />
                      )}
                      <span className="text-3xl font-black font-heading">
                        {comparisonData.delta_score >= 0 ? '+' : ''}
                        {comparisonData.delta_score.toFixed(1)}
                      </span>
                      <span className="text-xs font-normal opacity-75">pts</span>
                    </div>
                    <span className="text-[11px] font-bold">
                      {comparisonData.mejora
                        ? '¡Mejora de calidad comprobada!'
                        : 'Disminución de calidad'}
                    </span>
                  </div>

                  {/* Actual */}
                  <div className="p-4 rounded-2xl bg-uts-papel border border-uts-verde-escudo space-y-1 shadow-sm">
                    <span className="text-[10px] font-bold uppercase tracking-wider text-uts-verde-escudo block font-heading">
                      Evaluación Actual
                    </span>
                    <div className="text-2xl font-black text-uts-verde-escudo font-heading">
                      {comparisonData.score_actual.toFixed(1)}{' '}
                      <span className="text-xs font-normal text-uts-gris">/ 100</span>
                    </div>
                    <span className="badge bg-uts-blanco text-uts-verde-escudo border border-uts-arena text-[10px] font-bold">
                      {comparisonData.banda_actual}
                    </span>
                  </div>
                </div>

                {/* 2. Hallazgos Resueltos */}
                <div className="space-y-2">
                  <div className="flex items-center justify-between">
                    <span className="text-xs font-bold text-uts-tinta flex items-center gap-1.5 font-heading">
                      <CheckCircle2 className="w-4 h-4 text-emerald-400" />
                      <span>Hallazgos Resueltos ({comparisonData.hallazgos_resueltos.length})</span>
                    </span>
                    {comparisonData.hallazgos_resueltos.length > 0 && (
                      <span className="badge badge-approved text-[10px] font-bold">
                        Corregidos
                      </span>
                    )}
                  </div>

                  {comparisonData.hallazgos_resueltos.length === 0 ? (
                    <div className="p-3 rounded-xl bg-uts-papel border border-uts-arena text-xs text-uts-gris">
                      No se detectaron hallazgos superados respecto a la versión previa.
                    </div>
                  ) : (
                    <div className="space-y-2">
                      {comparisonData.hallazgos_resueltos.map((h, i) => (
                        <div
                          key={i}
                          className="p-3 rounded-xl bg-oliva-fondo border border-oliva flex items-start gap-2.5 text-xs text-uts-tinta"
                        >
                          <Check className="w-4 h-4 text-emerald-400 shrink-0 mt-0.5" />
                          <div className="flex-1">
                            <div className="flex items-center gap-2 mb-0.5">
                              <span className="font-mono font-bold text-oliva">{h.id_regla}</span>
                              <span className="badge badge-approved text-[10px] uppercase font-semibold">
                                {h.dimension}
                              </span>
                            </div>
                            <p className="text-uts-tinta leading-relaxed font-sans">{h.mensaje}</p>
                          </div>
                        </div>
                      ))}
                    </div>
                  )}
                </div>

                {/* 3. Hallazgos Nuevos (si existen) */}
                {comparisonData.hallazgos_nuevos.length > 0 && (
                  <div className="space-y-2">
                    <span className="text-xs font-bold text-rose-400 flex items-center gap-1.5 font-heading">
                      <AlertTriangle className="w-4 h-4 text-rose-400" />
                      <span>Nuevos Hallazgos Detectados ({comparisonData.hallazgos_nuevos.length})</span>
                    </span>
                    <div className="space-y-2">
                      {comparisonData.hallazgos_nuevos.map((h, i) => (
                        <div
                          key={i}
                          className="p-3 rounded-xl bg-arcilla-fondo border border-arcilla flex items-start gap-2.5 text-xs text-uts-tinta"
                        >
                          <AlertTriangle className="w-4 h-4 text-rose-400 shrink-0 mt-0.5" />
                          <div className="flex-1">
                            <div className="flex items-center gap-2 mb-0.5">
                              <span className="font-mono font-bold text-arcilla">{h.id_regla}</span>
                              <span className="badge badge-critical text-[10px] uppercase font-semibold">
                                {h.severidad}
                              </span>
                            </div>
                            <p className="text-uts-tinta leading-relaxed font-sans">{h.mensaje}</p>
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>
                )}

                {/* 4. Deltas por Dimensión */}
                {comparisonData.delta_dimensiones && (
                  <div className="space-y-2.5">
                    <span className="text-xs font-bold text-uts-tinta block font-heading">
                      Comparativa de Puntuación por Dimensión INVEST:
                    </span>
                    <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
                      {Object.entries(comparisonData.delta_dimensiones).map(([dim, deltaVal]) => {
                        const isPos = deltaVal > 0
                        const isNeg = deltaVal < 0
                        return (
                          <div
                            key={dim}
                            className="p-3 rounded-xl bg-uts-papel border border-uts-arena flex items-center justify-between text-xs"
                          >
                            <div>
                              <span className="font-bold text-uts-tinta block capitalize font-heading">
                                {dim.replace('_', ' ')}
                              </span>
                              <span className="text-[11px] text-uts-gris">
                                {isPos ? 'Mejora en dimensión' : isNeg ? 'Requiere atención' : 'Sin cambios'}
                              </span>
                            </div>

                            <span
                              className={`font-mono font-bold px-2 py-1 rounded text-xs ${
                                isPos
                                  ? 'bg-oliva-fondo text-oliva border border-oliva'
                                  : isNeg
                                  ? 'bg-arcilla-fondo text-arcilla border border-arcilla'
                                  : 'bg-uts-blanco text-uts-gris border border-uts-arena'
                              }`}
                            >
                              {isPos ? '+' : ''}
                              {deltaVal.toFixed(1)} pts
                            </span>
                          </div>
                        )
                      })}
                    </div>
                  </div>
                )}

                <div className="flex justify-end pt-2 border-t border-uts-arena">
                  <button
                    onClick={() => setIsCompareModalOpen(false)}
                    className="btn-primary text-xs px-5 py-2 rounded-lg shadow-sm"
                  >
                    Entendido
                  </button>
                </div>
              </div>
            )}
          </div>
        </div>
      )}

      {/* ─── MODAL: Matriz de Similitud Semántica y Redundancia (Sprint 5) ─── */}
      {isMatrixModalOpen && activeProject && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-velo backdrop-blur-sm animate-fade-in font-sans">
          <div className="relative w-full max-w-4xl bg-uts-blanco border border-uts-arena rounded-3xl shadow-2xl p-6 sm:p-8 max-h-[90vh] overflow-y-auto animate-fade-in-up space-y-6">
            <button
              onClick={() => setIsMatrixModalOpen(false)}
              className="absolute top-5 right-5 text-uts-gris hover:text-uts-tinta p-1 rounded-lg hover:bg-uts-papel transition-colors"
            >
              <X className="w-5 h-5" />
            </button>

            {/* Header del modal */}
            <div>
              <div className="flex items-center gap-2 mb-1.5">
                <span className="badge bg-uts-papel text-uts-verde-escudo border border-uts-arena text-xs font-bold">
                  <Network className="w-3.5 h-3.5" /> Sprint 5 · Sentence Transformers Multilingüe
                </span>
                <span className="uts-badge-acreditacion text-xs">
                  {projectMatrix?.modelo_usado || 'paraphrase-multilingual-MiniLM-L12-v2'}
                </span>
              </div>
              <h3 className="text-xl font-bold font-heading text-uts-tinta flex items-center gap-2">
                <span>Matriz de Similitud Semántica del Backlog</span>
                <span className="text-sm font-normal text-uts-gris">
                  · "{activeProject.name}"
                </span>
              </h3>
              <p className="text-xs text-uts-gris mt-1 font-sans">
                Mapa térmico de correlación semántica par a par entre historias de usuario para diagnosticar solapamientos funcionales y redundancias · UTS.
              </p>
            </div>

            {loadingMatrix ? (
              <div className="p-12 text-center text-uts-gris space-y-3">
                <Loader2 className="w-8 h-8 animate-spin mx-auto text-uts-verde-escudo" />
                <p className="text-xs font-sans">Calculando embeddings vectoriales y matriz de similitud coseno...</p>
              </div>
            ) : !projectMatrix || projectMatrix.total_stories < 2 ? (
              <div className="card p-8 text-center bg-uts-papel border border-dashed border-uts-arena space-y-3 shadow-sm">
                <AlertTriangle className="w-10 h-10 text-amber-400 mx-auto" />
                <h4 className="text-sm font-bold font-heading text-uts-tinta">
                  Se requieren al menos 2 historias en el proyecto
                </h4>
                <p className="text-xs text-uts-gris max-w-md mx-auto leading-relaxed font-sans">
                  Para generar la matriz de similitud y evaluar el índice de redundancia del backlog,
                  el proyecto debe contar con al menos 2 historias de usuario registradas.
                </p>
                <button
                  onClick={() => setIsMatrixModalOpen(false)}
                  className="px-4 py-2 rounded-lg bg-uts-blanco hover:bg-uts-papel border border-uts-arena text-uts-tinta text-xs font-semibold mt-2 shadow-sm"
                >
                  Cerrar
                </button>
              </div>
            ) : (
              <div className="space-y-6">
                {/* 1. Tarjetas de métricas de redundancia */}
                <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
                  <div className="p-4 rounded-2xl bg-uts-papel border border-uts-arena space-y-1 shadow-sm">
                    <span className="text-[10px] font-bold uppercase tracking-wider text-uts-gris block font-heading">
                      Historias Analizadas
                    </span>
                    <div className="text-2xl font-black text-uts-tinta font-heading">
                      {projectMatrix.total_stories}
                    </div>
                    <span className="text-[11px] text-uts-gris">
                      Total de requerimientos
                    </span>
                  </div>

                  <div className="p-4 rounded-2xl bg-uts-papel border border-uts-arena space-y-1 shadow-sm">
                    <span className="text-[10px] font-bold uppercase tracking-wider text-uts-gris block font-heading">
                      Pares Redundantes / Duplicados
                    </span>
                    <div className="text-2xl font-black text-uts-tinta font-heading">
                      {projectMatrix.duplicate_pairs_count}
                    </div>
                    <span className="text-[11px] text-uts-gris">
                      Similitud semántica ≥ 75%
                    </span>
                  </div>

                  <div
                    className={`p-4 rounded-2xl border flex flex-col justify-between shadow-sm ${
                      projectMatrix.nivel_redundancia === 'ALTO'
                        ? 'bg-arcilla-fondo border-arcilla text-arcilla'
                        : projectMatrix.nivel_redundancia === 'MEDIO'
                        ? 'bg-ocre-fondo border-[#5A4515] text-[#FCD34D]'
                        : 'bg-oliva-fondo border-oliva text-oliva'
                    }`}
                  >
                    <span className="text-[10px] font-bold uppercase tracking-wider block opacity-75 font-heading">
                      Índice de Redundancia del Backlog
                    </span>
                    <div className="text-2xl font-black my-0.5 font-heading">
                      {projectMatrix.indice_redundancia.toFixed(1)}%
                    </div>
                    <span className="text-[11px] font-bold">
                      Nivel de Solapamiento: {projectMatrix.nivel_redundancia}
                    </span>
                  </div>
                </div>

                {/* 2. Mapa Térmico / Matriz NxN */}
                <div className="space-y-2">
                  <span className="text-xs font-bold text-uts-tinta block font-heading">
                    Matriz de Calor de Similitud Coseno (NxN):
                  </span>
                  <div className="overflow-x-auto pb-2 border border-uts-arena rounded-2xl bg-uts-papel p-4 shadow-sm">
                    <table className="min-w-full text-center text-xs">
                      <thead>
                        <tr>
                          <th className="p-2 text-left text-uts-gris font-mono text-[10px] font-heading font-bold">
                            HU
                          </th>
                          {projectMatrix.stories.map((s, idx) => (
                            <th
                              key={s.id || idx}
                              className="p-2 font-mono text-[10px] text-uts-tinta font-bold max-w-[80px] truncate"
                              title={s.title}
                            >
                              #{idx + 1}
                            </th>
                          ))}
                        </tr>
                      </thead>
                      <tbody>
                        {projectMatrix.matrix.map((row, i) => (
                          <tr key={i} className="border-t border-uts-arena/60">
                            <td
                              className="p-2 text-left font-bold text-uts-tinta text-xs max-w-[140px] truncate font-heading"
                              title={projectMatrix.stories[i]?.title}
                            >
                              <span className="font-mono text-uts-verde-escudo mr-1.5 font-bold">#{i + 1}</span>
                              <span>{projectMatrix.stories[i]?.title}</span>
                            </td>
                            {row.map((score, j) => {
                              const pct = Math.round(score * 100)
                              const isDiagonal = i === j
                              const isCrit = score >= 0.88
                              const isHigh = score >= 0.75
                              const isMod = score >= 0.55

                              return (
                                <td key={j} className="p-1">
                                  <div
                                    className={`px-2 py-1.5 rounded-lg font-mono text-[11px] transition-all ${
                                      isDiagonal
                                        ? 'bg-uts-blanco text-uts-gris border border-uts-arena'
                                        : isCrit
                                        ? 'bg-arcilla-fondo text-arcilla border border-arcilla font-bold shadow-sm'
                                        : isHigh
                                        ? 'bg-ocre-fondo text-[#FCD34D] border border-[#5A4515] font-bold'
                                        : isMod
                                        ? 'bg-hueco text-tinta border border-[#1E3A8A] font-medium'
                                        : 'bg-uts-blanco text-uts-gris border border-uts-arena/60'
                                    }`}
                                    title={`Similitud entre #${i + 1} y #${j + 1}: ${pct}%`}
                                  >
                                    {pct}%
                                  </div>
                                </td>
                              )
                            })}
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>

                  {/* Leyenda del heatmap */}
                  <div className="flex flex-wrap items-center justify-end gap-3 text-[10px] text-uts-gris pt-1 font-sans">
                    <span className="flex items-center gap-1.5">
                      <span className="w-2.5 h-2.5 rounded bg-[#5A2525] border border-rose-400" />
                      <span>≥ 88% Duplicado</span>
                    </span>
                    <span className="flex items-center gap-1.5">
                      <span className="w-2.5 h-2.5 rounded bg-ocre-fondo border border-amber-400" />
                      <span>75% - 87% Alta redundancia</span>
                    </span>
                    <span className="flex items-center gap-1.5">
                      <span className="w-2.5 h-2.5 rounded bg-hueco border border-blue-400" />
                      <span>55% - 74% Afinidad</span>
                    </span>
                    <span className="flex items-center gap-1.5">
                      <span className="w-2.5 h-2.5 rounded bg-uts-blanco border border-uts-arena" />
                      <span>&lt; 55% Independiente</span>
                    </span>
                  </div>
                </div>

                {/* 3. Pares duplicados / redundantes */}
                <div className="space-y-2">
                  <span className="text-xs font-bold text-uts-tinta block font-heading">
                    Pares con Alta Redundancia o Duplicados ({projectMatrix.duplicate_pairs.length}):
                  </span>

                  {projectMatrix.duplicate_pairs.length === 0 ? (
                    <div className="p-4 rounded-xl bg-oliva-fondo border border-oliva text-xs text-uts-tinta flex items-center gap-2">
                      <CheckCircle2 className="w-4 h-4 text-emerald-400 shrink-0" />
                      <span>
                        ¡Excelente! No se identificaron historias duplicadas ni redundantes en este proyecto. Todas cumplen con el principio INVEST de independencia.
                      </span>
                    </div>
                  ) : (
                    <div className="space-y-2.5">
                      {projectMatrix.duplicate_pairs.map((pair, idx) => (
                        <div
                          key={idx}
                          className="p-3.5 rounded-xl bg-uts-papel border border-uts-arena flex flex-col sm:flex-row sm:items-center justify-between gap-3 text-xs shadow-sm"
                        >
                          <div className="space-y-1">
                            <div className="flex items-center gap-2">
                              <span className="font-bold text-uts-tinta font-heading">
                                {pair.story_a.title}
                              </span>
                              <span className="text-uts-gris font-bold">vs</span>
                              <span className="font-bold text-uts-tinta font-heading">
                                {pair.story_b.title}
                              </span>
                              <span
                                className={`badge text-[10px] font-bold ${
                                  pair.score >= 0.88
                                    ? 'badge-critical'
                                    : 'badge-mayor'
                                }`}
                              >
                                {pair.clasificacion.replace('_', ' ')}
                              </span>
                            </div>
                            <p className="text-[11px] text-uts-gris font-sans">{pair.diagnostico}</p>
                            <p className="text-[10px] text-uts-gris italic font-sans">
                              Sugerencia: {pair.recomendacion}
                            </p>
                          </div>

                          <div className="text-right shrink-0">
                            <span className="text-lg font-black text-uts-tinta font-heading">
                              {pair.porcentaje.toFixed(1)}%
                            </span>
                            <span className="text-[9px] uppercase font-bold text-uts-gris block font-heading">
                              Similitud
                            </span>
                          </div>
                        </div>
                      ))}
                    </div>
                  )}
                </div>

                {/* Botón cerrar */}
                <div className="flex justify-end pt-2 border-t border-uts-arena">
                  <button
                    onClick={() => setIsMatrixModalOpen(false)}
                    className="btn-primary text-xs px-5 py-2 rounded-lg shadow-sm"
                  >
                    Entendido
                  </button>
                </div>
              </div>
            )}
          </div>
        </div>
      )}

      {/* Modal de Valoración Docente Experta (Sprint 6) */}
      {reviewStory && (
        <TeacherReviewModal
          isOpen={isReviewModalOpen}
          onClose={() => {
            setIsReviewModalOpen(false)
            setReviewStory(null)
          }}
          story={reviewStory}
          existingReview={reviewStory.latest_review}
          onReviewSaved={() => {
            queryClient.invalidateQueries({ queryKey: ['story', selectedStoryId] })
            queryClient.invalidateQueries({ queryKey: ['stories', selectedProjectId] })
            queryClient.invalidateQueries({ queryKey: ['projects'] })
            queryClient.invalidateQueries({ queryKey: ['story-history', selectedStoryId] })
            setIsReviewModalOpen(false)
            setReviewStory(null)
            addToast('success', 'Valoración docente guardada correctamente.')
          }}
        />
      )}
    </div>
  )
}
