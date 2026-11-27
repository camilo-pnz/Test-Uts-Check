import React, { useState, useRef, useEffect } from 'react'
import { useAppStore } from '../store'

/**
 * Botón flotante de accesibilidad (esquina inferior izquierda).
 * Reúne tema, tamaño del texto, alto contraste y el mapa de atajos.
 */
export const FloatingAccessibility: React.FC = () => {
  const {
    highContrastMode,
    toggleHighContrast,
    theme,
    toggleTheme,
    fontScale,
    changeFontScale,
    openShortcutsModal,
  } = useAppStore()

  const [isOpen, setIsOpen] = useState(false)
  const menuRef = useRef<HTMLDivElement>(null)
  const botonRef = useRef<HTMLButtonElement>(null)

  // Cerrar al hacer clic por fuera
  useEffect(() => {
    if (!isOpen) return
    const alPulsarFuera = (e: MouseEvent) => {
      if (menuRef.current && !menuRef.current.contains(e.target as Node)) {
        setIsOpen(false)
      }
    }
    document.addEventListener('mousedown', alPulsarFuera)
    return () => document.removeEventListener('mousedown', alPulsarFuera)
  }, [isOpen])

  // Cerrar con Escape y devolver el foco al botón
  useEffect(() => {
    if (!isOpen) return
    const alTeclear = (e: KeyboardEvent) => {
      if (e.key === 'Escape') {
        setIsOpen(false)
        botonRef.current?.focus()
      }
    }
    window.addEventListener('keydown', alTeclear)
    return () => window.removeEventListener('keydown', alTeclear)
  }, [isOpen])

  const boton =
    'inline-flex min-h-[44px] min-w-[44px] items-center justify-center rounded-lg border-tema border-linea-fuerte px-3 font-heading text-sm font-bold text-tinta transition-colors duration-200 hover:bg-hueco disabled:cursor-not-allowed disabled:opacity-50'
  const fila = 'flex items-center justify-between gap-3 border-t border-linea py-3 first:border-t-0'
  const rotulo = 'text-[0.9375rem] font-semibold text-tinta'
  const detalle = 'block text-[0.8125rem] font-normal text-tinta-suave'

  return (
    <div ref={menuRef} className="fixed bottom-4 left-4 z-40 print:hidden sm:bottom-5 sm:left-5">
      {isOpen && (
        <div
          id="panel-accesibilidad"
          role="dialog"
          aria-label="Opciones de accesibilidad"
          className="animate-fade-in absolute bottom-[calc(100%+10px)] left-0 w-[calc(100vw-2rem)] max-w-[304px] rounded-xl border-tema border-linea-fuerte bg-hoja px-4 pb-2.5 pt-1.5 text-tinta shadow-[0_12px_32px_rgba(0,0,0,0.22)]"
        >
          <h2 className="mb-1 mt-3 font-heading text-base font-extrabold tracking-tight">
            Accesibilidad
          </h2>

          <div className={fila}>
            <span className={rotulo}>
              Tema
              <span className={detalle}>{theme === 'oscuro' ? 'Oscuro' : 'Claro'}</span>
            </span>
            <button
              id="btn-theme-toggle"
              type="button"
              onClick={toggleTheme}
              aria-label={theme === 'oscuro' ? 'Cambiar a tema claro' : 'Cambiar a tema oscuro'}
              className={boton}
            >
              {theme === 'oscuro' ? 'Claro' : 'Oscuro'}
            </button>
          </div>

          <div className={fila}>
            <span className={rotulo}>Tamaño del texto</span>
            <div className="flex items-center gap-1.5">
              <button
                type="button"
                onClick={() => changeFontScale(-0.1)}
                disabled={fontScale <= 0.9}
                aria-label="Reducir el tamaño del texto"
                className={boton}
              >
                A−
              </button>
              <output aria-live="polite" className="min-w-[44px] text-center font-bold tabular-nums">
                {Math.round(fontScale * 100)}%
              </output>
              <button
                type="button"
                onClick={() => changeFontScale(0.1)}
                disabled={fontScale >= 1.3}
                aria-label="Aumentar el tamaño del texto"
                className={boton}
              >
                A+
              </button>
            </div>
          </div>

          <div className={fila}>
            <span className={rotulo}>
              Alto contraste
              <span className={detalle}>Blanco, negro y amarillo</span>
            </span>
            <button
              id="btn-nav-high-contrast"
              type="button"
              onClick={toggleHighContrast}
              aria-pressed={highContrastMode}
              className={`${boton} ${
                highContrastMode ? 'border-bosque bg-bosque text-sobre-bosque hover:bg-bosque' : ''
              }`}
            >
              {highContrastMode ? 'Activado' : 'Activar'}
            </button>
          </div>

          <div className="border-t border-linea pt-2 text-[0.8125rem] text-tinta-suave">
            <p>Atajos: Alt+T tema · Alt+H contraste</p>
            <button
              id="btn-nav-shortcuts"
              type="button"
              onClick={() => {
                setIsOpen(false)
                openShortcutsModal()
              }}
              className="mt-1 inline-flex min-h-[36px] items-center font-semibold text-enlace underline underline-offset-4"
            >
              Ver todos los atajos (Alt+K)
            </button>
          </div>
        </div>
      )}

      <button
        ref={botonRef}
        type="button"
        id="btn-floating-accessibility"
        onClick={() => setIsOpen(!isOpen)}
        aria-label="Accesibilidad"
        aria-expanded={isOpen}
        aria-controls="panel-accesibilidad"
        title="Accesibilidad"
        className={`grid h-12 w-12 place-items-center rounded-full border-tema border-linea-fuerte text-tinta shadow-[0_4px_14px_rgba(0,0,0,0.25)] transition-colors duration-200 hover:bg-hueco ${
          isOpen ? 'bg-hueco' : 'bg-hoja'
        }`}
      >
        <svg
          viewBox="0 0 24 24"
          fill="none"
          stroke="currentColor"
          strokeWidth="1.8"
          strokeLinecap="round"
          strokeLinejoin="round"
          aria-hidden="true"
          className="h-7 w-7"
        >
          <circle cx="12" cy="12" r="10" />
          <circle cx="12" cy="7.3" r="1.2" fill="currentColor" stroke="none" />
          <path d="M6.8 10.2l5.2.9 5.2-.9M12 11.1V15m0 0l-2.4 4.3M12 15l2.4 4.3" />
        </svg>
      </button>
    </div>
  )
}
