import axios from 'axios'

export const ENTRADA_BLOQUEADA_EVENT = 'hucheck:entrada-bloqueada'

export interface EntradaBloqueada {
  code: string
  tipo: 'texto_aleatorio' | 'sin_sentido' | 'prompt_injection' | 'usuario_pausado' | string
  campo?: string
  fragmento?: string
  mensaje: string
  /** Identificador del registro, para reclamar el bloqueo */
  bloqueo_id?: number
  /** Solo en pausa por reincidencia */
  reintentar_en_segundos?: number
}

/**
 * Texto legible de un error de la API. Usa `detail` cuando es un texto; en los 422 de
 * validación (arreglo de objetos de Pydantic) toma el primer `msg`, sin el prefijo técnico.
 */
export const mensajeDeError = (err: unknown, porDefecto: string): string => {
  const detalle: unknown = axios.isAxiosError(err) ? err.response?.data?.detail : undefined
  if (typeof detalle === 'string' && detalle.trim()) return detalle
  if (Array.isArray(detalle)) {
    const primero: unknown = detalle[0]
    const msg =
      primero && typeof primero === 'object' && 'msg' in primero ? String(primero.msg) : ''
    if (msg.trim()) return msg.replace(/^Value error,\s*/i, '')
  }
  return porDefecto
}

export const api = axios.create({
  baseURL: '/api/v1',
  headers: {
    'Content-Type': 'application/json',
  },
})

// Interceptor para inyectar token JWT desde Zustand (persistido en localStorage)
api.interceptors.request.use((config) => {
  try {
    const rawAuth = localStorage.getItem('hu-check-auth')
    if (rawAuth) {
      const parsed = JSON.parse(rawAuth)
      const token = parsed?.state?.token
      if (token) {
        config.headers.Authorization = `Bearer ${token}`
      }
    }
  } catch {
    // Si falla parseo, continuar sin token
  }
  return config
})

// Interceptor para manejar respuestas y errores 401
api.interceptors.response.use(
  (response) => response,
  (error) => {
    // Blindaje de entradas: el backend cortó la petición (texto aleatorio, sin sentido o inyección)
    const detalle = error.response?.data?.detail
    const bloqueada = error.response?.status === 422 && detalle?.code === 'ENTRADA_NO_PERMITIDA'
    const pausado = error.response?.status === 429 && detalle?.code === 'USUARIO_PAUSADO'
    if (bloqueada || pausado) {
      window.dispatchEvent(
        new CustomEvent<EntradaBloqueada>(ENTRADA_BLOQUEADA_EVENT, { detail: detalle })
      )
      // Los manejadores de error existentes esperan un texto en `detail`
      error.response.data.detail = detalle.mensaje
    }
    if (error.response?.status === 401) {
      // Token inválido o expirado
      const rawAuth = localStorage.getItem('hu-check-auth')
      if (rawAuth) {
        try {
          const parsed = JSON.parse(rawAuth)
          if (parsed?.state?.token) {
            // Limpiar sesión local si expiró
            localStorage.removeItem('hu-check-auth')
            window.dispatchEvent(new Event('auth:expired'))
          }
        } catch {
          // ignore
        }
      }
    }
    return Promise.reject(error)
  }
)
