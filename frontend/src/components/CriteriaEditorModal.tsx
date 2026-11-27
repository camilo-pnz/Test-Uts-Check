import React, { useState } from 'react'
import { Loader2, Plus, Trash2, X } from 'lucide-react'

interface Props {
  title: string
  description: string
  initial: string[]
  isSaving: boolean
  onSave: (criteria: string[]) => void
  onClose: () => void
}

/** Editor de una lista de criterios de aceptación (usado por el docente). */
export const CriteriaEditorModal: React.FC<Props> = ({
  title,
  description,
  initial,
  isSaving,
  onSave,
  onClose,
}) => {
  const [items, setItems] = useState<string[]>(initial.length > 0 ? initial : [''])

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-velo backdrop-blur-sm animate-fade-in font-sans">
      <div className="relative w-full max-w-xl bg-uts-blanco border border-uts-arena rounded-2xl shadow-2xl p-6 max-h-[85vh] overflow-y-auto">
        <button onClick={onClose} className="absolute top-4 right-4 text-uts-gris hover:text-uts-tinta">
          <X className="w-5 h-5" />
        </button>
        <h3 className="text-lg font-bold font-heading text-uts-tinta mb-1">{title}</h3>
        <p className="text-xs text-uts-gris mb-4">{description}</p>

        <div className="space-y-2">
          {items.map((value, i) => (
            <div key={i} className="flex items-start gap-2">
              <span className="font-mono text-uts-verde-escudo font-bold text-xs pt-2.5">{i + 1}.</span>
              <textarea
                rows={2}
                value={value}
                onChange={(e) => setItems(items.map((v, j) => (j === i ? e.target.value : v)))}
                placeholder="Ej. Debe validar el correo institucional antes de guardar"
                className="flex-1 px-3 py-2 bg-uts-papel border border-uts-arena rounded-xl text-xs text-uts-tinta placeholder-uts-gris focus:outline-none focus:border-uts-verde-escudo"
              />
              <button
                type="button"
                onClick={() => setItems(items.filter((_, j) => j !== i))}
                className="p-2 text-rose-600 hover:text-rose-700"
                title="Quitar criterio"
              >
                <Trash2 className="w-4 h-4" />
              </button>
            </div>
          ))}
        </div>

        <button
          type="button"
          onClick={() => setItems([...items, ''])}
          className="mt-3 text-xs font-bold text-uts-verde-escudo flex items-center gap-1"
        >
          <Plus className="w-3.5 h-3.5" /> Agregar criterio
        </button>

        <div className="flex justify-end gap-2 mt-6">
          <button
            type="button"
            onClick={onClose}
            className="px-4 py-2 rounded-lg border border-uts-arena text-xs text-uts-gris hover:text-uts-tinta"
          >
            Cancelar
          </button>
          <button
            type="button"
            disabled={isSaving}
            onClick={() => onSave(items.map((c) => c.trim()).filter(Boolean))}
            className="btn-primary text-xs px-5 py-2 flex items-center gap-2 rounded-lg"
          >
            {isSaving && <Loader2 className="w-3.5 h-3.5 animate-spin" />}
            <span>Guardar criterios</span>
          </button>
        </div>
      </div>
    </div>
  )
}
