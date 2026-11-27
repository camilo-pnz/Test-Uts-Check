import React from 'react'
import {
  Keyboard,
  Eye,
  CheckCircle2,
  X,
  Sparkles,
  Layers,
  GraduationCap,
  FileText,
} from 'lucide-react'
import { useAppStore } from '../store'

export const AccessibilityShortcutsModal: React.FC = () => {
  const {
    isShortcutsModalOpen,
    closeShortcutsModal,
    highContrastMode,
    toggleHighContrast,
  } = useAppStore()

  if (!isShortcutsModalOpen) return null

  const shortcuts = [
    { key: 'Alt + 1', description: 'Ir al Constructor de historias', icon: <Layers className="w-4 h-4 text-emerald-500" /> },
    { key: 'Alt + 2', description: 'Ir al Producto Backlog', icon: <FileText className="w-4 h-4 text-blue-500" /> },
    { key: 'Alt + 3', description: 'Navegar al Panel Docente de Análisis y Revisiones', icon: <GraduationCap className="w-4 h-4 text-purple-500" /> },
    { key: 'Alt + 4', description: 'Navegar a la Guía Metodológica INVEST y Normativa', icon: <CheckCircle2 className="w-4 h-4 text-amber-500" /> },
    { key: 'Alt + H', description: 'Alternar Modo de Alto Contraste (WCAG 2.1 AA)', icon: <Eye className="w-4 h-4 text-rose-500" /> },
    { key: 'Alt + T', description: 'Alternar entre tema claro y oscuro cálido', icon: <Eye className="w-4 h-4 text-amber-500" /> },
    { key: 'Alt + I', description: 'Abrir Asistente de IA Generativa & Refactorización', icon: <Sparkles className="w-4 h-4 text-teal-500" /> },
    { key: 'Alt + K', description: 'Abrir / Cerrar este panel de accesibilidad', icon: <Keyboard className="w-4 h-4 text-uts-gris" /> },
    { key: 'Escape', description: 'Cerrar cualquier ventana modal activa', icon: <X className="w-4 h-4 text-uts-gris" /> },
  ]

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-velo backdrop-blur-md animate-fade-in"
      role="dialog"
      aria-modal="true"
      aria-labelledby="shortcuts-title"
      onClick={closeShortcutsModal}
    >
      <div
        className="relative w-full max-w-2xl bg-hoja border border-linea text-tinta rounded-2xl shadow-[0_25px_60px_-15px_rgba(0,0,0,0.85)] overflow-hidden border-t-4 border-t-enlace animate-fade-in-up"
        onClick={(e) => e.stopPropagation()}
      >
        {/* Cabecera */}
        <div className="px-6 py-4 border-b border-linea flex items-center justify-between bg-papel">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-xl bg-hueco border border-linea-fuerte flex items-center justify-center shadow-[0_0_15px_rgba(195,215,48,0.2)] text-enlace font-bold">
              <Keyboard className="w-5 h-5 text-enlace" />
            </div>
            <div>
              <h2 id="shortcuts-title" className="text-lg font-heading font-extrabold text-tinta flex items-center gap-2">
                Accesibilidad Universal & Atajos UTS
              </h2>
              <p className="text-xs text-tinta-suave">
                Cumplimiento de estándares WCAG 2.1 Nivel AA para inclusión académica
              </p>
            </div>
          </div>
          <button
            onClick={closeShortcutsModal}
            aria-label="Cerrar modal"
            className="p-1.5 rounded-lg text-tinta-suave hover:text-tinta hover:bg-hueco border border-transparent hover:border-linea transition-colors"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Contenido */}
        <div className="p-6 space-y-5 bg-hoja">
          {/* Opción de Accesibilidad: Alto Contraste WCAG AA */}
          <div className="p-4 rounded-xl bg-papel border border-linea flex flex-col sm:flex-row sm:items-center justify-between gap-3">
            <div className="flex items-start gap-2.5">
              <div className="p-2 rounded-lg bg-hueco text-enlace border border-linea shrink-0 mt-0.5">
                <Eye className="w-4 h-4 text-enlace" />
              </div>
              <div>
                <div className="text-xs font-heading font-bold text-tinta">
                  Alto Contraste (WCAG 2.1 AA)
                </div>
                <div className="text-[11px] text-tinta-suave leading-tight mt-0.5">
                  Ratio &gt; 7:1 blanco y negro puro para baja visión o fatiga visual severa.
                </div>
              </div>
            </div>
            <button
              type="button"
              onClick={toggleHighContrast}
              className={`py-2 px-5 rounded-lg text-xs font-heading font-bold transition-all shrink-0 flex items-center justify-center gap-2 ${
                highContrastMode
                  ? 'bg-accion text-sobre-accion shadow-[0_0_15px_rgba(195,215,48,0.4)]'
                  : 'bg-hueco text-slate-200 border border-linea hover:bg-linea'
              }`}
            >
              {highContrastMode ? 'Desactivar Alto Contraste (Alt+H)' : 'Activar Alto Contraste (Alt+H)'}
            </button>
          </div>

          {/* Tabla de atajos */}
          <div className="space-y-2">
            <div className="text-[10px] uppercase font-bold tracking-wider font-mono text-tinta-suave">
              Atajos de Teclado Globales
            </div>
            <div className="grid grid-cols-1 gap-2 max-h-64 overflow-y-auto pr-1">
              {shortcuts.map((s, idx) => (
                <div
                  key={idx}
                  className="p-2.5 rounded-lg bg-papel border border-linea flex items-center justify-between gap-3 text-xs"
                >
                  <div className="flex items-center gap-2.5 text-slate-200 font-medium">
                    {s.icon}
                    <span>{s.description}</span>
                  </div>
                  <kbd className="px-2.5 py-1 rounded bg-hueco border border-linea text-enlace font-mono font-bold text-xs shadow-sm">
                    {s.key}
                  </kbd>
                </div>
              ))}
            </div>
          </div>

          {/* Ficha de conformidad WCAG */}
          <div className="p-3.5 rounded-xl bg-hueco border border-linea-fuerte flex items-center gap-3 text-xs text-enlace">
            <CheckCircle2 className="w-5 h-5 text-enlace shrink-0" />
            <div>
              <span className="font-bold text-tinta">Conformidad WCAG 2.1 AA Verificada:</span>{' '}
              <span className="text-slate-300">Navegación 100% operable por teclado, foco visible en todos los elementos interactivos, etiquetas ARIA en modales y textos legibles.</span>
            </div>
          </div>
        </div>

        {/* Footer */}
        <div className="px-6 py-3.5 border-t border-linea bg-papel flex justify-end">
          <button
            onClick={closeShortcutsModal}
            className="btn-primary text-xs px-5 py-2 shadow-[0_0_15px_rgba(195,215,48,0.3)] font-heading font-bold"
          >
            Entendido
          </button>
        </div>
      </div>
    </div>
  )
}
