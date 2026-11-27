export type UserRole = 'ADMIN' | 'DOCENTE' | 'ESTUDIANTE'

export interface User {
  id: number
  email: string
  full_name: string
  role: UserRole
  is_active: boolean
  created_at: string
}

export interface AuthResponse {
  access_token: string
  token_type: string
  user: User
}

export type ProjectStatus = 'ACTIVO' | 'ARCHIVADO'

export interface Project {
  id: number
  name: string
  description: string | null
  status: ProjectStatus
  owner_id: number
  docente_id?: number | null
  estudiante_id?: number | null
  created_at: string
  updated_at: string
  owner?: User
  docente?: User
  estudiante?: User
  general_criteria?: ProjectCriterion[]
}

export type StoryStatus = 'DRAFT' | 'SUBMITTED' | 'EVALUATED' | 'APPROVED' | 'REJECTED'

export interface AcceptanceCriteria {
  id?: number
  description: string
  order: number
  by_teacher?: boolean
}

export interface ProjectCriterion {
  id: number
  description: string
  order: number
}

// ─── Sprint 8: Requerimientos del docente ────────────────────────────────────

export type RequirementType = 'FUNCIONAL' | 'NO_FUNCIONAL'
export type RequirementPriority = 'ALTA' | 'MEDIA' | 'BAJA'

export interface RequirementSummary {
  id: number
  code: string
  title: string
}

export interface Requirement extends RequirementSummary {
  project_id: number
  type: RequirementType
  description: string | null
  priority: RequirementPriority
  order: number
  created_by_id: number | null
  created_at: string
  updated_at: string
  stories_count: number
}

export interface RequirementInput {
  code?: string
  type: RequirementType
  title: string
  description?: string | null
  priority: RequirementPriority
}

export interface ScoresDimensiones {
  estructura: number
  claridad: number
  atomicidad: number
  estimabilidad: number
  criterios_ac: number
}

export interface FindingItem {
  id_regla: string
  nombre: string
  dimension: string
  severidad: 'CRÍTICO' | 'MAYOR' | 'MENOR'
  mensaje: string
  sugerencia: string
  valor_detectado?: string | null
  impacto_dimension?: number
}

export interface ExplicacionRegla {
  id_regla: string
  nombre: string
  severidad: string
  impacto_dimension: number
  impacto_global: number
}

export interface ExplicacionDimension {
  dimension: string
  descripcion: string
  peso: number
  score: number
  contribucion: number
  perdida: number
  limitado_a_cero: boolean
  reglas_aplicadas: ExplicacionRegla[]
}

export interface Explicacion {
  formula: string
  score_global: number
  perdida_total: number
  dimensiones: ExplicacionDimension[]
  rubrica_version: string
  catalogo_version?: string | null
}

export interface HallazgosPorSeveridad {
  CRÍTICO: number
  MAYOR: number
  MENOR: number
}

export interface EvaluationResult {
  score_global: number
  banda: 'Aprobada' | 'Requiere revisión' | 'Rechazada' | string
  icono_banda: string
  scores_dimensiones: ScoresDimensiones
  hallazgos: FindingItem[]
  n_hallazgos_por_severidad: HallazgosPorSeveridad
  texto_original: string
  rubrica_version: string
  catalogo_version?: string | null
  explicacion?: Explicacion | null
  analisis_criterios?: CriterioAnalizado[]
  sugerencias_plantilla?: SugerenciaPlantilla[]
  metadatos?: Record<string, unknown> | null
  evaluated_at?: string
  id?: number
}

export interface ClausulasBDD {
  dado?: string | null
  cuando?: string | null
  entonces?: string | null
  y?: string[]
}

export interface CriterioAnalizado {
  indice: number
  texto: string
  es_gherkin: boolean
  estado_bdd: 'COMPLETO' | 'INCOMPLETO' | 'NO_GHERKIN'
  tiene_dado?: boolean
  tiene_cuando?: boolean
  tiene_entonces?: boolean
  clausulas: ClausulasBDD
  terminos_vagos: Array<{ termino: string; categoria: string; sugerencia: string }>
  sugerencia_bdd?: string | null
}

export interface SugerenciaPlantilla {
  id: string
  tipo: 'CANONICA' | 'ATOMICIDAD' | 'BDD_CRITERIO' | 'PRECISION_METRICA'
  titulo: string
  descripcion: string
  texto_original: string
  texto_sugerido: string
  accion: 'REEMPLAZAR_HISTORIA' | 'DIVIDIR_HISTORIA' | 'REEMPLAZAR_CRITERIO' | 'AGREGAR_CRITERIO'
}

export interface StoryComparison {
  story_id: number
  evaluacion_anterior_id: number
  evaluacion_actual_id: number
  score_anterior: number
  score_actual: number
  delta_score: number
  banda_anterior: string
  banda_actual: string
  mejora: boolean
  hallazgos_resueltos: FindingItem[]
  hallazgos_nuevos: FindingItem[]
  hallazgos_persistentes: FindingItem[]
  delta_dimensiones: Record<string, number>
  fecha_anterior: string
  fecha_actual: string
}

export interface Story {
  id: number
  title: string
  text: string
  version: number
  status: StoryStatus
  project_id: number
  author_id: number
  requirement_id?: number | null
  requirement?: RequirementSummary | null
  created_at: string
  updated_at: string
  acceptance_criteria: AcceptanceCriteria[]
  last_evaluation?: EvaluationResult | null
  evaluations?: EvaluationResult[]
  author?: User
  last_editor?: User | null
  expert_reviews?: ExpertReview[]
  latest_review?: ExpertReview | null
}

// ─── Sprint 5: Similitud Semántica y Duplicados ─────────────────────────────

export interface SemanticSimilarityResult {
  score: number
  porcentaje: number
  clasificacion: 'DUPLICADO_EXACTO' | 'ALTA_REDUNDANCIA' | 'SIMILITUD_MODERADA' | 'INDEPENDIENTE' | string
  nivel: 'Crítico' | 'Alto' | 'Medio' | 'Bajo' | string
  diagnostico: string
  recomendacion: string
  es_duplicado: boolean
  color: 'rose' | 'amber' | 'blue' | 'emerald' | string
  modelo_usado: string
}

export interface DuplicateMatchItem {
  story_id: number | null
  title: string
  text: string
  version: number
  score: number
  porcentaje: number
  clasificacion: string
  nivel: string
  diagnostico: string
  recomendacion: string
  es_duplicado: boolean
  color: string
}

export interface CheckDuplicatesResponse {
  target_text: string
  total_evaluated: number
  duplicates_found_count: number
  matches: DuplicateMatchItem[]
  threshold_used: number
  modelo_usado: string
}

export interface DuplicatePairItem {
  story_a: { id: number; title: string; version: number }
  story_b: { id: number; title: string; version: number }
  score: number
  porcentaje: number
  clasificacion: string
  nivel: string
  diagnostico: string
  recomendacion: string
}

export interface ProjectSimilarityMatrix {
  project_id: number
  total_stories: number
  duplicate_pairs_count: number
  indice_redundancia: number
  nivel_redundancia: 'ALTO' | 'MEDIO' | 'BAJO' | string
  stories: Array<{ id: number; title: string; version: number }>
  matrix: number[][]
  duplicate_pairs: DuplicatePairItem[]
  modelo_usado: string
}

// ─── Sprint 6: Panel Docente, Valoración Experta & Métricas ──────────────────

export interface ExpertReview {
  id: number
  story_id: number
  evaluator_id: number
  evaluator_name: string
  evaluator_email: string
  evaluator_role: string
  score_experto: number
  banda_experto: 'Aprobada' | 'Requiere revision' | 'Rechazada' | string
  comentarios?: string | null
  scores_dimensiones?: Record<string, number> | null
  criterios_evaluados?: Record<string, unknown>[] | null
  created_at: string
  updated_at: string
}

export interface ExpertReviewCreatePayload {
  score_experto: number
  banda_experto: string
  comentarios?: string | null
  scores_dimensiones?: Record<string, number> | null
  criterios_evaluados?: Record<string, unknown>[] | null
}

export interface BandaDistributionItem {
  count: number
  porcentaje: number
}

export interface TopFindingItem {
  id_regla: string
  nombre: string
  severidad: string
  frecuencia: number
  porcentaje_historias: number
  sugerencia: string
}

export interface ConcordanceSummary {
  total_comparadas: number
  concordancia_exacta_banda_pct: number
  brecha_promedio_score: number
  tendencia: 'DOCENTE_MAS_ESTRICTO' | 'CONCORDANTE' | 'DOCENTE_MAS_PERMISIVO' | string
}

export interface ProjectAnalytics {
  project_id: number
  project_name: string
  total_historias: number
  historias_evaluadas: number
  historias_con_revision_docente: number
  cobertura_evaluacion_pct: number
  score_promedio_auto: number
  score_promedio_docente: number | null
  distribucion_bandas: Record<string, BandaDistributionItem>
  promedios_dimensiones: Record<string, number>
  dimension_mas_critica: string
  dimension_mas_solida: string
  top_hallazgos_frecuentes: TopFindingItem[]
  concordancia_evaluadores: ConcordanceSummary | null
  indice_redundancia: number | null
  nivel_redundancia: string | null
}

// ─── Sprint 7: IA Generativa Desacoplada & Seguridad ──────────────────────────

export interface ImproveStoryRequest {
  text: string
  findings?: FindingItem[] | null
  criteria?: string[] | null
}

export interface ImproveStoryResponse {
  historia_reescrita: string
  criterios_sugeridos: string[]
  explicacion_cambios: string[]
  proveedor_usado: string
  latencia_ms: number
  es_valida?: boolean
}

export interface GenerateCriteriaRequest {
  text: string
  count?: number
}

export interface GenerateCriteriaResponse {
  historia_origen: string
  criterios: string[]
  total: number
  proveedor_usado: string
  latencia_ms: number
}

export interface ExplainRuleRequest {
  rule_id: string
  context?: string
}

export interface ExplainRuleResponse {
  id_regla: string
  nombre: string
  explicacion: string
  solucion_recomendada: string
  contexto_evaluado?: string | null
}

export interface AssistantStatus {
  proveedor_activo: string
  ollama: {
    disponible: boolean
    url: string
    modelo: string
  }
  gemini: {
    configurado: boolean
    modelo: string
  }
  fallback_heuristico_disponible: boolean
  modo_desacoplado: boolean
}

export interface OWASPChecklistItem {
  codigo: string
  nombre: string
  estado: string
  descripcion: string
  mecanismo_implementado: string
}

export interface SecurityBlock {
  id: number
  user_id: number | null
  usuario: string | null
  usuario_rol: string | null
  ip: string
  tipo: string
  campo: string
  fragmento: string
  ruta: string
  estado: 'REGISTRADO' | 'APELADO' | 'FALSO_POSITIVO' | 'CONFIRMADO' | string
  apelacion_motivo: string | null
  created_at: string
  resuelto_at: string | null
  resuelto_por: string | null
}

export interface SecurityBlocksResponse {
  total: number
  pendientes_de_revision: number
  por_tipo: Record<string, number>
  usuarios_en_pausa: string[]
  bloqueos: SecurityBlock[]
}

export interface SecurityAuditResponse {
  cumplimiento_general_pct: number
  items: OWASPChecklistItem[]
  rate_limit_activo: boolean
  cabeceras_seguridad_activas: boolean
  max_input_length: number
  servidor_seguro: string
  /** Problemas de configuración detectados en el servidor (vacío si todo está bien) */
  problemas_configuracion?: string[]
}

export type EvaluationEngineMode = 'pnl' | 'ia' | 'hybrid'
export type ConstructionMode = 'free' | 'guided_pnl' | 'copilot_ia'

export interface EvaluateStoryWithAIRequest {
  text: string
  criteria?: string[] | null
}

export interface EvaluateStoryWithAIResponse {
  score_global: number
  banda: string
  icono_banda: string
  scores_dimensiones: Record<string, number>
  analisis_cualitativo: string
  fortalezas: string[]
  recomendaciones: string[]
  proveedor_usado: string
  latencia_ms: number
}

export interface AssistConstructionRequest {
  role?: string
  action?: string
  benefit?: string
  idea_previa?: string
}

export interface AssistConstructionResponse {
  historia_sugerida: string
  criterios_sugeridos: string[]
  rol: string
  accion: string
  beneficio: string
  consejo_pedagogico: string
  proveedor_usado: string
  latencia_ms: number
}

