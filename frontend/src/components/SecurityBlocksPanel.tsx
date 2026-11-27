import React, { useState } from 'react'
import { mensajeDeError } from '../api/client'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { Check, Loader2, X } from 'lucide-react'
import { securityApi } from '../api'
import { useAppStore } from '../store'
import type { SecurityBlock } from '../types'

const TIPO: Record<string, string> = {
  texto_aleatorio: 'Texto aleatorio',
  sin_sentido: 'Sin sentido',
  prompt_injection: 'Inyección de prompt',
}

const ESTADO: Record<string, { texto: string; clase: string }> = {
  REGISTRADO: { texto: 'Registrado', clase: 'bg-hueco text-tinta' },
  APELADO: { texto: 'Reclamado', clase: 'bg-ocre-fondo text-ocre' },
  FALSO_POSITIVO: { texto: 'Era válido', clase: 'bg-oliva-fondo text-oliva' },
  CONFIRMADO: { texto: 'Confirmado', clase: 'bg-arcilla-fondo text-arcilla' },
}

/** Panel docente: entradas bloqueadas por el blindaje, reclamos y usuarios en pausa. */
export const SecurityBlocksPanel: React.FC = () => {
  const { addToast } = useAppStore()
  const queryClient = useQueryClient()
  const [soloReclamos, setSoloReclamos] = useState(false)

  const { data, isLoading } = useQuery({
    queryKey: ['security-blocks', soloReclamos],
    queryFn: () => securityApi.listBlocks(soloReclamos ? 'APELADO' : undefined),
    refetchInterval: 60_000,
  })

  const resolver = useMutation({
    mutationFn: (p: { id: number; estado: 'FALSO_POSITIVO' | 'CONFIRMADO' }) =>
      securityApi.resolveBlock(p.id, p.estado),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['security-blocks'] })
      addToast('success', 'Bloqueo revisado.')
    },
    onError: (err: unknown) => {
      addToast('error', mensajeDeError(err, 'No se pudo guardar la revisión.'))
    },
  })

  const bloqueos: SecurityBlock[] = data?.bloqueos || []

  return (
    <section aria-labelledby="titulo-bloqueos" className="tarjeta space-y-5 p-6 sm:p-7">
      <div className="flex flex-wrap items-end justify-between gap-x-8 gap-y-3">
        <div>
          <h2 id="titulo-bloqueos" className="text-[1.4rem] font-extrabold tracking-[-0.01em]">
            Textos bloqueados por seguridad
          </h2>
          <p className="mt-1 text-[0.9375rem] text-tinta-suave">
            {data
              ? `${data.total} en total · ${data.pendientes_de_revision} ${
                  data.pendientes_de_revision === 1 ? 'reclamo' : 'reclamos'
                } por revisar`
              : 'Entradas que el sistema rechazó y reclamos de los estudiantes.'}
          </p>
        </div>
        <label className="flex min-h-[44px] cursor-pointer items-center gap-2 text-[0.9375rem] text-tinta">
          <input
            type="checkbox"
            checked={soloReclamos}
            onChange={(e) => setSoloReclamos(e.target.checked)}
            className="h-4 w-4 accent-[var(--accion)]"
          />
          Solo reclamos pendientes
        </label>
      </div>

      {data && data.usuarios_en_pausa.length > 0 && (
        <p className="rounded-[10px] border-tema border-current bg-arcilla-fondo px-4 py-3 text-[0.9375rem] text-arcilla">
          <strong>En pausa por intentos repetidos:</strong> {data.usuarios_en_pausa.join(', ')}
        </p>
      )}

      {isLoading ? (
        <p role="status" className="flex items-center gap-2 text-tinta-suave">
          <Loader2 aria-hidden="true" className="h-4 w-4 animate-spin" /> Cargando bloqueos…
        </p>
      ) : bloqueos.length === 0 ? (
        <p className="text-tinta-suave">
          {soloReclamos ? 'No hay reclamos pendientes.' : 'No se ha bloqueado ningún texto.'}
        </p>
      ) : (
        <div className="relative overflow-x-auto rounded-[10px] border-tema border-linea">
          <table className="w-full min-w-[760px] text-left text-[0.9375rem] text-tinta">
            <thead className="border-b-tema border-linea bg-papel font-heading text-sm text-tinta-suave">
              <tr>
                <th scope="col" className="px-4 py-3 font-bold">Fecha</th>
                <th scope="col" className="px-4 py-3 font-bold">Usuario</th>
                <th scope="col" className="px-4 py-3 font-bold">Motivo</th>
                <th scope="col" className="px-4 py-3 font-bold">Texto rechazado</th>
                <th scope="col" className="px-4 py-3 font-bold">Estado</th>
                <th scope="col" className="px-4 py-3 font-bold">Revisión</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-linea">
              {bloqueos.map((b) => {
                const estado = ESTADO[b.estado] || ESTADO.REGISTRADO
                const resuelto = b.estado === 'FALSO_POSITIVO' || b.estado === 'CONFIRMADO'
                return (
                  <tr key={b.id} className="align-top">
                    <td className="whitespace-nowrap px-4 py-3 text-sm tabular-nums text-tinta-suave">
                      {new Date(b.created_at).toLocaleString()}
                    </td>
                    <td className="px-4 py-3">{b.usuario || `Anónimo (${b.ip})`}</td>
                    <td className="whitespace-nowrap px-4 py-3">{TIPO[b.tipo] || b.tipo}</td>
                    <td className="max-w-xs px-4 py-3">
                      <span className="break-words">«{b.fragmento}»</span>
                      {b.apelacion_motivo && (
                        <span className="mt-1 block text-sm text-ocre">
                          Reclamo: {b.apelacion_motivo}
                        </span>
                      )}
                    </td>
                    <td className="px-4 py-3">
                      <span
                        className={`inline-block whitespace-nowrap rounded-full border-tema border-current px-2.5 py-0.5 font-heading text-[0.8125rem] font-bold ${estado.clase}`}
                      >
                        {estado.texto}
                      </span>
                    </td>
                    <td className="px-4 py-3">
                      {resuelto ? (
                        <span className="text-tinta-suave">{b.resuelto_por || 'Sin registro'}</span>
                      ) : (
                        <div className="flex flex-wrap gap-2">
                          <button
                            type="button"
                            disabled={resolver.isPending}
                            onClick={() => resolver.mutate({ id: b.id, estado: 'FALSO_POSITIVO' })}
                            className="boton-secundario min-h-[40px] px-3 text-sm"
                            title="El texto era legítimo: deja de contar para la pausa del usuario"
                          >
                            <Check aria-hidden="true" className="h-4 w-4" /> Era válido
                          </button>
                          <button
                            type="button"
                            disabled={resolver.isPending}
                            onClick={() => resolver.mutate({ id: b.id, estado: 'CONFIRMADO' })}
                            className="boton-secundario min-h-[40px] px-3 text-sm"
                            title="El bloqueo fue correcto"
                          >
                            <X aria-hidden="true" className="h-4 w-4" /> Bloqueo correcto
                          </button>
                        </div>
                      )}
                    </td>
                  </tr>
                )
              })}
            </tbody>
          </table>
        </div>
      )}
    </section>
  )
}
