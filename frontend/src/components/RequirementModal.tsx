import React, { useState } from 'react'
import { Loader2, X } from 'lucide-react'
import type { Requirement, RequirementInput, RequirementPriority, RequirementType } from '../types'

interface Props {
  /** Requerimiento a editar; sin él, el modal crea uno nuevo. */
  inicial?: Requirement | null
  isSaving: boolean
  onSave: (datos: RequirementInput) => void
  onClose: () => void
}

const CAMPO =
  'w-full px-3 py-2 bg-uts-papel border border-uts-arena rounded-xl text-sm text-uts-tinta placeholder-uts-gris focus:outline-none focus:border-uts-verde-escudo'
const ROTULO = 'block text-xs font-bold text-uts-tinta mb-1'

/** Alta y edición de un requerimiento del proyecto (solo docentes, Sprint 8). */
export const RequirementModal: React.FC<Props> = ({ inicial, isSaving, onSave, onClose }) => {
  const [code, setCode] = useState(inicial?.code ?? '')
  const [type, setType] = useState<RequirementType>(inicial?.type ?? 'FUNCIONAL')
  const [title, setTitle] = useState(inicial?.title ?? '')
  const [description, setDescription] = useState(inicial?.description ?? '')
  const [priority, setPriority] = useState<RequirementPriority>(inicial?.priority ?? 'MEDIA')

  const valido = title.trim().length >= 3

  const guardar = (e: React.FormEvent) => {
    e.preventDefault()
    if (!valido) return
    onSave({
      code: code.trim() || undefined,
      type,
      title: title.trim(),
      description: description.trim() || null,
      priority,
    })
  }

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-velo backdrop-blur-sm animate-fade-in font-sans">
      <form
        onSubmit={guardar}
        aria-labelledby="titulo-requerimiento"
        className="relative w-full max-w-xl bg-uts-blanco border border-uts-arena rounded-2xl shadow-2xl p-6 max-h-[85vh] overflow-y-auto"
      >
        <button
          type="button"
          onClick={onClose}
          aria-label="Cerrar"
          className="absolute top-4 right-4 text-uts-gris hover:text-uts-tinta"
        >
          <X className="w-5 h-5" />
        </button>
        <h3 id="titulo-requerimiento" className="text-lg font-bold font-heading text-uts-tinta mb-1">
          {inicial ? `Editar ${inicial.code}` : 'Nuevo requerimiento'}
        </h3>
        <p className="text-xs text-uts-gris mb-5">
          El estudiante desglosará este requerimiento en una o varias historias de usuario.
        </p>

        <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
          <div>
            <label htmlFor="req-tipo" className={ROTULO}>
              Tipo
            </label>
            <select
              id="req-tipo"
              value={type}
              onChange={(e) => setType(e.target.value as RequirementType)}
              className={CAMPO}
            >
              <option value="FUNCIONAL">Funcional</option>
              <option value="NO_FUNCIONAL">No funcional</option>
            </select>
          </div>
          <div>
            <label htmlFor="req-prioridad" className={ROTULO}>
              Prioridad
            </label>
            <select
              id="req-prioridad"
              value={priority}
              onChange={(e) => setPriority(e.target.value as RequirementPriority)}
              className={CAMPO}
            >
              <option value="ALTA">Alta</option>
              <option value="MEDIA">Media</option>
              <option value="BAJA">Baja</option>
            </select>
          </div>
          <div>
            <label htmlFor="req-codigo" className={ROTULO}>
              Código <span className="font-normal text-uts-gris">(opcional)</span>
            </label>
            <input
              id="req-codigo"
              value={code}
              onChange={(e) => setCode(e.target.value)}
              maxLength={20}
              placeholder={type === 'FUNCIONAL' ? 'RF-01' : 'RNF-01'}
              className={CAMPO}
            />
          </div>
        </div>

        <div className="mt-4">
          <label htmlFor="req-titulo" className={ROTULO}>
            Título
          </label>
          <input
            id="req-titulo"
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            maxLength={255}
            placeholder="Ej. Consulta de calificaciones por semestre"
            className={CAMPO}
            required
          />
        </div>

        <div className="mt-4">
          <label htmlFor="req-descripcion" className={ROTULO}>
            Descripción <span className="font-normal text-uts-gris">(opcional)</span>
          </label>
          <textarea
            id="req-descripcion"
            rows={4}
            value={description}
            onChange={(e) => setDescription(e.target.value)}
            maxLength={2000}
            placeholder="Ej. El sistema debe permitir que el estudiante consulte sus notas de cada corte y su promedio acumulado."
            className={CAMPO}
          />
        </div>

        <p className="mt-2 text-[11px] text-uts-gris">
          Si dejas el código vacío se asigna el siguiente libre (RF-01, RF-02… o RNF-01…).
        </p>

        <div className="flex justify-end gap-2 mt-6">
          <button
            type="button"
            onClick={onClose}
            className="px-4 py-2 rounded-lg border border-uts-arena text-xs text-uts-gris hover:text-uts-tinta"
          >
            Cancelar
          </button>
          <button
            type="submit"
            disabled={isSaving || !valido}
            className="btn-primary text-xs px-5 py-2 flex items-center gap-2 rounded-lg disabled:opacity-50"
          >
            {isSaving && <Loader2 className="w-3.5 h-3.5 animate-spin" />}
            <span>{inicial ? 'Guardar cambios' : 'Agregar requerimiento'}</span>
          </button>
        </div>
      </form>
    </div>
  )
}
