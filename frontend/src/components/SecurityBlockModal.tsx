import React, { useEffect, useRef, useState } from 'react'
import { Loader2, ShieldAlert } from 'lucide-react'
import { ENTRADA_BLOQUEADA_EVENT, type EntradaBloqueada } from '../api/client'
import { securityApi } from '../api'

const TITULOS: Record<string, string> = {
  texto_aleatorio: 'Texto aleatorio detectado',
  sin_sentido: 'Texto sin sentido detectado',
  prompt_injection: 'Intento de manipulación detectado',
  usuario_pausado: 'Acceso en pausa temporal',
}

type EstadoReclamo = 'inicial' | 'enviando' | 'enviado' | 'error'

/**
 * Ventana emergente global: aparece cuando el backend corta una petición porque el texto
 * enviado es aleatorio, carece de sentido o intenta una inyección de prompt, o cuando el
 * usuario quedó en pausa por reincidir. Permite reclamar el bloqueo («Creo que es un error»).
 */
export const SecurityBlockModal: React.FC = () => {
  const [bloqueo, setBloqueo] = useState<EntradaBloqueada | null>(null)
  const [reclamo, setReclamo] = useState<EstadoReclamo>('inicial')
  const [motivo, setMotivo] = useState('')
  const botonRef = useRef<HTMLButtonElement>(null)

  useEffect(() => {
    const onBloqueo = (e: Event) => {
      setBloqueo((e as CustomEvent<EntradaBloqueada>).detail)
      setReclamo('inicial')
      setMotivo('')
    }
    window.addEventListener(ENTRADA_BLOQUEADA_EVENT, onBloqueo)
    return () => window.removeEventListener(ENTRADA_BLOQUEADA_EVENT, onBloqueo)
  }, [])

  useEffect(() => {
    if (!bloqueo) return
    botonRef.current?.focus()
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') setBloqueo(null)
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [bloqueo])

  if (!bloqueo) return null

  const enPausa = bloqueo.tipo === 'usuario_pausado'
  const minutos = bloqueo.reintentar_en_segundos
    ? Math.max(1, Math.ceil(bloqueo.reintentar_en_segundos / 60))
    : null

  const enviarReclamo = async () => {
    if (!bloqueo.bloqueo_id) return
    setReclamo('enviando')
    try {
      await securityApi.appealBlock(bloqueo.bloqueo_id, motivo.trim() || undefined)
      setReclamo('enviado')
    } catch {
      setReclamo('error')
    }
  }

  return (
    <div
      className="fixed inset-0 z-[200] flex items-center justify-center p-4 bg-black/85 backdrop-blur-sm"
      role="alertdialog"
      aria-modal="true"
      aria-labelledby="bloqueo-titulo"
      aria-describedby="bloqueo-mensaje"
    >
      <div className="w-full max-w-md bg-papel border-2 border-rose-500 rounded-2xl p-6 space-y-4 shadow-2xl">
        <div className="flex items-center gap-3">
          <div className="p-2.5 rounded-xl bg-rose-500/15 border border-rose-500/40">
            <ShieldAlert className="w-6 h-6 text-rose-400" />
          </div>
          <div>
            <p className="text-[11px] font-mono font-bold uppercase tracking-widest text-rose-400">
              Acción no permitida
            </p>
            <h3 id="bloqueo-titulo" className="text-lg font-bold text-tinta">
              {TITULOS[bloqueo.tipo] || 'Entrada no permitida'}
            </h3>
          </div>
        </div>

        <p id="bloqueo-mensaje" className="text-sm text-[#CBD5E1] leading-relaxed">
          {bloqueo.mensaje}{' '}
          {enPausa
            ? minutos && `Podrás intentarlo de nuevo en unos ${minutos} minuto(s).`
            : 'La operación fue cancelada y no se guardó ni evaluó nada.'}
        </p>

        {bloqueo.fragmento && (
          <div className="p-3 rounded-xl bg-hueco border border-linea">
            <span className="text-[10px] font-bold uppercase tracking-wider text-tinta-suave block mb-1">
              Texto rechazado
            </span>
            <p className="text-xs text-rose-200 font-mono break-words">«{bloqueo.fragmento}»</p>
          </div>
        )}

        {/* Reclamo: «Creo que es un error» */}
        {bloqueo.bloqueo_id && reclamo !== 'enviado' && (
          <div className="space-y-2 pt-1 border-t border-linea">
            <label htmlFor="bloqueo-motivo" className="text-xs text-tinta-suave block pt-3">
              ¿Tu texto era legítimo? Cuéntale al docente por qué (opcional):
            </label>
            <textarea
              id="bloqueo-motivo"
              rows={2}
              maxLength={500}
              value={motivo}
              onChange={(e) => setMotivo(e.target.value)}
              className="w-full px-3 py-2 bg-hueco border border-linea rounded-xl text-xs text-tinta focus:outline-none focus:border-enlace"
            />
            {reclamo === 'error' && (
              <p className="text-xs text-rose-300">
                No se pudo enviar el reclamo. Inténtalo de nuevo.
              </p>
            )}
          </div>
        )}
        {reclamo === 'enviado' && (
          <p className="text-xs text-oliva bg-oliva-fondo border border-oliva rounded-xl p-3">
            Reclamo enviado. Un docente revisará el texto; si era válido, el bloqueo dejará de
            contar en tu historial.
          </p>
        )}

        <div className="flex justify-end gap-2">
          {bloqueo.bloqueo_id && reclamo !== 'enviado' && (
            <button
              type="button"
              disabled={reclamo === 'enviando'}
              onClick={enviarReclamo}
              className="px-4 py-2 rounded-lg border border-linea text-[#CBD5E1] hover:text-tinta text-sm font-semibold flex items-center gap-2 disabled:opacity-50"
            >
              {reclamo === 'enviando' && <Loader2 className="w-3.5 h-3.5 animate-spin" />}
              Creo que es un error
            </button>
          )}
          <button
            ref={botonRef}
            type="button"
            onClick={() => setBloqueo(null)}
            className="px-5 py-2 rounded-lg bg-rose-600 hover:bg-rose-500 text-white text-sm font-bold"
          >
            Entendido
          </button>
        </div>
      </div>
    </div>
  )
}
