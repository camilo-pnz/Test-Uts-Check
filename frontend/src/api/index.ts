import { api } from './client'
import type {
  AuthResponse,
  EvaluationResult,
  Project,
  ProjectStatus,
  Requirement,
  RequirementInput,
  Story,
  StoryComparison,
  User,
  UserRole,
  SemanticSimilarityResult,
  CheckDuplicatesResponse,
  ProjectSimilarityMatrix,
  ExpertReview,
  ExpertReviewCreatePayload,
  ProjectAnalytics,
  ImproveStoryRequest,
  ImproveStoryResponse,
  GenerateCriteriaRequest,
  GenerateCriteriaResponse,
  ExplainRuleRequest,
  ExplainRuleResponse,
  AssistantStatus,
  SecurityAuditResponse,
  SecurityBlock,
  SecurityBlocksResponse,
  EvaluateStoryWithAIRequest,
  EvaluateStoryWithAIResponse,
  AssistConstructionRequest,
  AssistConstructionResponse,
} from '../types'

// ─── Health API ──────────────────────────────────────────────────────────────
export const healthApi = {
  check: async (): Promise<{
    status: string
    version: string
    sprint?: number
    sprint_title?: string
    demo_mode?: boolean
    base_datos?: 'activa' | 'inactiva'
    formulario_opinion?: string | null
  }> => {
    const res = await api.get('/health', { baseURL: '/api' })
    return res.data
  },
}

// ─── Evaluation NLP API ──────────────────────────────────────────────────────
export const evaluateApi = {
  evaluateHU: async (
    texto: string,
    criterios?: string[],
    metadatos?: Record<string, unknown>
  ): Promise<EvaluationResult> => {
    const res = await api.post<EvaluationResult>('/evaluate', {
      texto,
      criterios: criterios && criterios.length > 0 ? criterios : undefined,
      metadatos,
    })
    return res.data
  },
}

// ─── Auth API ────────────────────────────────────────────────────────────────
export const authApi = {
  register: async (params: {
    email: string
    password: string
    full_name: string
    role?: UserRole
    codigo_invitacion?: string
  }): Promise<AuthResponse> => {
    const res = await api.post<AuthResponse>('/auth/register', {
      email: params.email,
      password: params.password,
      full_name: params.full_name,
      role: params.role || 'ESTUDIANTE',
      codigo_invitacion: params.codigo_invitacion || undefined,
    })
    return res.data
  },

  /** Cuentas demo de 1 clic: solo responde si el backend tiene DEMO_MODE activo. */
  demoLogin: async (email: string): Promise<AuthResponse> => {
    const res = await api.post<AuthResponse>('/auth/demo-login', { email })
    return res.data
  },

  login: async (username: string, password: string): Promise<AuthResponse> => {
    const form = new URLSearchParams()
    form.append('username', username)
    form.append('password', password)

    const res = await api.post<AuthResponse>('/auth/login', form, {
      headers: {
        'Content-Type': 'application/x-www-form-urlencoded',
      },
    })
    return res.data
  },

  getMe: async (): Promise<User> => {
    const res = await api.get<User>('/auth/me')
    return res.data
  },

  getUsers: async (role?: UserRole): Promise<User[]> => {
    const params = role ? { role } : {}
    const res = await api.get<User[]>('/auth/users', { params })
    return res.data
  },
}

// ─── Projects API ────────────────────────────────────────────────────────────
export const projectsApi = {
  list: async (): Promise<Project[]> => {
    const res = await api.get<Project[]>('/projects')
    return res.data
  },

  create: async (params: {
    name: string
    description?: string
    docente_id?: number | null
    estudiante_id?: number | null
  }): Promise<Project> => {
    const res = await api.post<Project>('/projects', params)
    return res.data
  },

  get: async (id: number): Promise<Project> => {
    const res = await api.get<Project>(`/projects/${id}`)
    return res.data
  },

  update: async (
    id: number,
    params: {
      name?: string
      description?: string
      status?: ProjectStatus
      docente_id?: number | null
      estudiante_id?: number | null
    }
  ): Promise<Project> => {
    const res = await api.put<Project>(`/projects/${id}`, params)
    return res.data
  },

  /** Un docente toma un proyecto que aún no tiene docente asignado. */
  claim: async (id: number): Promise<Project> => {
    const res = await api.post<Project>(`/projects/${id}/claim`)
    return res.data
  },

  setCriteria: async (id: number, criteria: string[]): Promise<Project> => {
    const res = await api.put<Project>(`/projects/${id}/criteria`, { criteria })
    return res.data
  },

  archive: async (id: number): Promise<void> => {
    await api.delete(`/projects/${id}`)
  },

  delete: async (id: number): Promise<void> => {
    await api.delete(`/projects/${id}`)
  },
}

// ─── Requerimientos del docente (Sprint 8) ───────────────────────────────────
export const requirementsApi = {
  list: async (projectId: number): Promise<Requirement[]> => {
    const res = await api.get<Requirement[]>(`/projects/${projectId}/requirements`)
    return res.data
  },

  create: async (projectId: number, params: RequirementInput): Promise<Requirement> => {
    const res = await api.post<Requirement>(`/projects/${projectId}/requirements`, params)
    return res.data
  },

  update: async (id: number, params: Partial<RequirementInput>): Promise<Requirement> => {
    const res = await api.put<Requirement>(`/requirements/${id}`, params)
    return res.data
  },

  delete: async (id: number): Promise<void> => {
    await api.delete(`/requirements/${id}`)
  },
}

// ─── Stories API ─────────────────────────────────────────────────────────────
export const storiesApi = {
  list: async (projectId: number): Promise<Story[]> => {
    const res = await api.get<Story[]>(`/projects/${projectId}/stories`)
    return res.data
  },

  create: async (
    projectId: number,
    params: {
      title: string
      text: string
      acceptance_criteria?: Array<{ description: string; order?: number }>
      requirement_id?: number | null
    }
  ): Promise<Story> => {
    const res = await api.post<Story>(
      `/projects/${projectId}/stories`,
      params
    )
    return res.data
  },

  setTeacherCriteria: async (storyId: number, criteria: string[]): Promise<Story> => {
    const res = await api.put<Story>(`/stories/${storyId}/teacher-criteria`, { criteria })
    return res.data
  },

  get: async (storyId: number): Promise<Story> => {
    const res = await api.get<Story>(`/stories/${storyId}`)
    return res.data
  },

  update: async (
    storyId: number,
    params: {
      title?: string
      text?: string
      acceptance_criteria?: Array<{ description: string; order?: number }>
      requirement_id?: number | null
    }
  ): Promise<Story> => {
    const res = await api.put<Story>(`/stories/${storyId}`, params)
    return res.data
  },

  reEvaluate: async (storyId: number): Promise<EvaluationResult> => {
    const res = await api.post<EvaluationResult>(`/stories/${storyId}/evaluate`)
    return res.data
  },

  delete: async (storyId: number): Promise<void> => {
    await api.delete(`/stories/${storyId}`)
  },

  getHistory: async (storyId: number): Promise<EvaluationResult[]> => {
    const res = await api.get<EvaluationResult[]>(`/stories/${storyId}/history`)
    return res.data
  },

  compare: async (
    storyId: number,
    vAnteriorId?: number,
    vActualId?: number
  ): Promise<StoryComparison> => {
    const params: Record<string, number> = {}
    if (vAnteriorId) params.v_anterior_id = vAnteriorId
    if (vActualId) params.v_actual_id = vActualId
    const res = await api.get<StoryComparison>(`/stories/${storyId}/compare`, {
      params,
    })
    return res.data
  },
}

// ─── Semantic API (Sprint 5) ────────────────────────────────────────────────
export const semanticApi = {
  compareTwo: async (textoA: string, textoB: string): Promise<SemanticSimilarityResult> => {
    const res = await api.post<SemanticSimilarityResult>('/semantic/similarity', {
      texto_a: textoA,
      texto_b: textoB,
    })
    return res.data
  },

  checkDuplicates: async (params: {
    texto_objetivo: string
    story_id?: number
    project_id?: number
    candidates?: Array<{ id?: number; title: string; text: string; version?: number }>
    threshold?: number
  }): Promise<CheckDuplicatesResponse> => {
    const res = await api.post<CheckDuplicatesResponse>('/semantic/check-duplicates', params)
    return res.data
  },

  getProjectMatrix: async (
    projectId: number,
    threshold?: number
  ): Promise<ProjectSimilarityMatrix> => {
    const res = await api.get<ProjectSimilarityMatrix>(`/semantic/projects/${projectId}/matrix`, {
      params: threshold !== undefined ? { threshold } : {},
    })
    return res.data
  },

  getStoryDuplicates: async (
    storyId: number,
    threshold?: number
  ): Promise<CheckDuplicatesResponse> => {
    const res = await api.get<CheckDuplicatesResponse>(`/semantic/stories/${storyId}/duplicates`, {
      params: threshold !== undefined ? { threshold } : {},
    })
    return res.data
  },
}

// ─── Analytics API (Sprint 6) ───────────────────────────────────────────────
export const analyticsApi = {
  getProjectAnalytics: async (projectId: number): Promise<ProjectAnalytics> => {
    const res = await api.get<ProjectAnalytics>(`/analytics/projects/${projectId}`)
    return res.data
  },
}

// ─── Reviews API (Sprint 6) ─────────────────────────────────────────────────
export const reviewsApi = {
  getStoryReviews: async (storyId: number): Promise<ExpertReview[]> => {
    const res = await api.get<ExpertReview[]>(`/stories/${storyId}/reviews`)
    return res.data
  },

  createOrUpdateReview: async (
    storyId: number,
    payload: ExpertReviewCreatePayload
  ): Promise<ExpertReview> => {
    const res = await api.post<ExpertReview>(`/stories/${storyId}/reviews`, payload)
    return res.data
  },

  deleteReview: async (reviewId: number): Promise<void> => {
    await api.delete(`/reviews/${reviewId}`)
  },
}

// ─── Exports API (Sprint 6) ─────────────────────────────────────────────────
export const exportsApi = {
  downloadCsv: async (projectId: number, projectName: string = 'proyecto'): Promise<void> => {
    const res = await api.get(`/exports/projects/${projectId}/csv`, {
      responseType: 'blob',
    })
    const url = window.URL.createObjectURL(new Blob([res.data], { type: 'text/csv;charset=utf-8;' }))
    const link = document.createElement('a')
    link.href = url
    link.setAttribute('download', `reporte_hucheck_${projectName.toLowerCase().replace(/\s+/g, '_')}_${projectId}.csv`)
    document.body.appendChild(link)
    link.click()
    link.remove()
    window.URL.revokeObjectURL(url)
  },

  downloadXlsx: async (projectId: number, projectName: string = 'proyecto'): Promise<void> => {
    const res = await api.get(`/exports/projects/${projectId}/xlsx`, {
      responseType: 'blob',
    })
    const url = window.URL.createObjectURL(
      new Blob([res.data], {
        type: 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
      })
    )
    const link = document.createElement('a')
    link.href = url
    link.setAttribute('download', `reporte_hucheck_${projectName.toLowerCase().replace(/\s+/g, '_')}_${projectId}.xlsx`)
    document.body.appendChild(link)
    link.click()
    link.remove()
    window.URL.revokeObjectURL(url)
  },

  getJson: async (projectId: number): Promise<Record<string, unknown>> => {
    const res = await api.get(`/exports/projects/${projectId}/json`)
    return res.data
  },
}

// ─── Assistant API (Sprint 7) ───────────────────────────────────────────────
export const assistantApi = {
  getStatus: async (): Promise<AssistantStatus> => {
    const res = await api.get<AssistantStatus>('/assistant/status')
    return res.data
  },

  improveStory: async (params: ImproveStoryRequest): Promise<ImproveStoryResponse> => {
    const res = await api.post<ImproveStoryResponse>('/assistant/improve-story', params)
    return res.data
  },

  generateCriteria: async (params: GenerateCriteriaRequest): Promise<GenerateCriteriaResponse> => {
    const res = await api.post<GenerateCriteriaResponse>('/assistant/generate-criteria', params)
    return res.data
  },

  explainRule: async (params: ExplainRuleRequest): Promise<ExplainRuleResponse> => {
    const res = await api.post<ExplainRuleResponse>('/assistant/explain-rule', params)
    return res.data
  },

  evaluateStoryWithAI: async (
    params: EvaluateStoryWithAIRequest
  ): Promise<EvaluateStoryWithAIResponse> => {
    const res = await api.post<EvaluateStoryWithAIResponse>(
      '/assistant/evaluate-story',
      params
    )
    return res.data
  },

  assistConstruction: async (
    params: AssistConstructionRequest
  ): Promise<AssistConstructionResponse> => {
    const res = await api.post<AssistConstructionResponse>(
      '/assistant/assist-construction',
      params
    )
    return res.data
  },
}

// ─── Security Audit API (Sprint 7) ──────────────────────────────────────────
export const securityApi = {
  getAudit: async (): Promise<SecurityAuditResponse> => {
    const res = await api.get<SecurityAuditResponse>('/security/audit')
    return res.data
  },

  listBlocks: async (estado?: string): Promise<SecurityBlocksResponse> => {
    const res = await api.get<SecurityBlocksResponse>('/security/blocks', {
      params: estado ? { estado } : undefined,
    })
    return res.data
  },

  appealBlock: async (id: number, motivo?: string): Promise<SecurityBlock> => {
    const res = await api.post<SecurityBlock>(`/security/blocks/${id}/appeal`, { motivo })
    return res.data
  },

  resolveBlock: async (
    id: number,
    estado: 'FALSO_POSITIVO' | 'CONFIRMADO'
  ): Promise<SecurityBlock> => {
    const res = await api.put<SecurityBlock>(`/security/blocks/${id}/resolve`, { estado })
    return res.data
  },
}


