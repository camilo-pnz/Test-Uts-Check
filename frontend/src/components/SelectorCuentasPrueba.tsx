import React, { useEffect, useRef, useState } from 'react'
import { createPortal } from 'react-dom'
import { useQueryClient } from '@tanstack/react-query'
import { GraduationCap, Loader2, User as UserIcon, X } from 'lucide-react'
import { mensajeDeError } from '../api/client'
import { authApi } from '../api'
import { useAppStore } from '../store'
import { useModoDemo } from '../hooks/useModoDemo'
import type { UserRole } from '../types'

interface CuentaPrueba {
  email: string
  nombre: string
  detalle?: string
}

// Cuentas de prueba del backend (app/core/demo.py). Sin contraseñas: entran por /auth/demo-login.
const DOCENTES: CuentaPrueba[] = [
  { email: 'docente@correo.uts.edu.co', nombre: 'Prof. Carlos Mantilla', detalle: 'Principal' },
  { email: 'docente.alvarez@correo.uts.edu.co', nombre: 'Prof. Martha Álvarez', detalle: 'Calidad de software' },
  { email: 'docente.rodriguez@correo.uts.edu.co', nombre: 'Prof. Javier Rodríguez', detalle: 'Metodologías ágiles' },
  { email: 'docente.valencia@correo.uts.edu.co', nombre: 'Prof. Elena Valencia', detalle: 'Arquitectura de software' },
]

const ALUMNOS: CuentaPrueba[] = [
  { email: 'estudiante@correo.uts.edu.co', nombre: 'Estudiante Demo Principal', detalle: 'Principal' },
  { email: 'estudiante.andres@correo.uts.edu.co', nombre: 'Andrés Felipe Gómez' },
  { email: 'estudiante.camila@correo.uts.edu.co', nombre: 'Camila Andrea Morales' },
  { email: 'estudiante.diego@correo.uts.edu.co', nombre: 'Diego Fernando Castro' },
  { email: 'estudiante.laura@correo.uts.edu.co', nombre: 'Laura Sofía Mendoza' },
  { email: 'estudiante.mateo@correo.uts.edu.co', nombre: 'Mateo Alejandro Rueda' },
  { email: 'estudiante.valentina@correo.uts.edu.co', nombre: 'Valentina Ortiz Ríos' },
  { email: 'estudiante.sebastian@correo.uts.edu.co', nombre: 'Sebastián Camilo Silva' },
  { email: 'estudiante.mariana@correo.uts.edu.co', nombre: 'Mariana Lucía Peña' },
  { email: 'estudiante.julian@correo.uts.edu.co', nombre: 'Julián David Duarte' },
  { email: 'estudiante.gabriela@correo.uts.edu.co', nombre: 'Gabriela María Torres' },
  { email: 'estudiante.nicolas@correo.uts.edu.co', nombre: 'Nicolás Esteban Vargas' },
]

/** Ctrl + Alt + «-» (fila principal o teclado numérico). */
const esAtajoCuentasPrueba = (e: KeyboardEvent): boolean =>
  e.ctrlKey &&
  e.altKey &&
  (e.key === '-' || e.code === 'Minus' || e.code === 'NumpadSubtract' || e.code === 'Slash')

/**
 * Selector oculto de cuentas de prueba. No tiene botón visible: se abre con Ctrl + Alt + «-»
 * y solo funciona si el backend tiene el modo demo activo (en producción no hace nada).
 */
export const SelectorCuentasPrueba: React.FC = () => {
  const { user, login, addToast } = useAppStore()
  const queryClient = useQueryClient()
  const modoDemo = useModoDemo()
  const [abierto, setAbierto] = useState(false)
  const [rol, setRol] = useState<UserRole>('ESTUDIANTE')
  const [cargando, setCargando] = useState<string | null>(null)
  const panelRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    const alPulsar = (e: KeyboardEvent) => {
      if (modoDemo && esAtajoCuentasPrueba(e)) {
        e.preventDefault()
        setAbierto((v) => !v)
        return
      }
      if (e.key === 'Escape') setAbierto(false)
    }
    window.addEventListener('keydown', alPulsar)
    return () => window.removeEventListener('keydown', alPulsar)
  }, [modoDemo])

  // Al abrir, mostrar la lista del rol de la sesión actual y llevar el foco al panel
  useEffect(() => {
    if (abierto) {
      if (user?.role === 'DOCENTE' || user?.role === 'ESTUDIANTE') setRol(user.role)
      panelRef.current?.focus()
    }
  }, [abierto, user?.role])

  if (!abierto || !modoDemo) return null

  const entrar = async (cuenta: CuentaPrueba) => {
    setCargando(cuenta.email)
    try {
      const res = await authApi.demoLogin(cuenta.email)
      login(res.access_token, res.user)
      queryClient.invalidateQueries()
      addToast('success', `Sesión iniciada como ${res.user.full_name}`)
      setAbierto(false)
    } catch (err) {
      addToast('error', mensajeDeError(err, 'No se pudo entrar con la cuenta de prueba.'))
    } finally {
      setCargando(null)
    }
  }

  const cuentas = rol === 'DOCENTE' ? DOCENTES : ALUMNOS
  const pestana = (valor: UserRole, texto: string, total: number, Icono: typeof UserIcon) => (
    <button
      type="button"
      role="tab"
      aria-selected={rol === valor}
      onClick={() => setRol(valor)}
      className={`flex flex-1 items-center justify-center gap-2 rounded-xl border px-3 py-2.5 font-heading text-sm font-bold transition-colors ${
        rol === valor
          ? 'border-enlace bg-hueco text-tinta'
          : 'border-linea text-tinta-suave hover:border-linea-fuerte hover:text-tinta'
      }`}
    >
      <Icono aria-hidden="true" className="h-4 w-4" />
      {texto} ({total})
    </button>
  )

  return createPortal(
    <div
      className="legacy-dark dark fixed inset-0 z-[120] flex items-center justify-center bg-velo p-4 backdrop-blur-sm"
      onClick={(e) => {
        if (e.target === e.currentTarget) setAbierto(false)
      }}
    >
      <div
        ref={panelRef}
        tabIndex={-1}
        role="dialog"
        aria-modal="true"
        aria-labelledby="titulo-cuentas-prueba"
        className="relative w-full max-w-md rounded-2xl border border-linea bg-hoja p-5 font-sans shadow-2xl outline-none"
      >
        <button
          type="button"
          onClick={() => setAbierto(false)}
          aria-label="Cerrar"
          className="absolute right-4 top-4 text-tinta-suave hover:text-tinta"
        >
          <X className="h-5 w-5" />
        </button>
        <h2 id="titulo-cuentas-prueba" className="font-heading text-lg font-bold text-tinta">
          Entrar con una cuenta de prueba
        </h2>
        <p className="mt-1 text-xs text-tinta-suave">
          {user ? `Sesión actual: ${user.full_name}` : 'Elige si quieres entrar como alumno o como docente.'}
        </p>

        <div role="tablist" aria-label="Tipo de cuenta" className="mt-4 flex gap-2">
          {pestana('ESTUDIANTE', 'Alumno', ALUMNOS.length, UserIcon)}
          {pestana('DOCENTE', 'Docente', DOCENTES.length, GraduationCap)}
        </div>

        <ul role="tabpanel" className="mt-3 max-h-80 space-y-1 overflow-y-auto pr-1">
          {cuentas.map((c) => {
            const actual = user?.email === c.email
            return (
              <li key={c.email}>
                <button
                  type="button"
                  disabled={!!cargando}
                  onClick={() => entrar(c)}
                  aria-current={actual ? 'true' : undefined}
                  className={`flex w-full items-center justify-between gap-3 rounded-xl border px-3 py-2 text-left text-sm transition-colors ${
                    actual ? 'border-enlace bg-hueco' : 'border-transparent hover:border-linea hover:bg-papel'
                  }`}
                >
                  <span className="min-w-0">
                    <span className="block truncate font-semibold text-tinta">{c.nombre}</span>
                    <span className="block truncate text-xs text-tinta-suave">
                      {c.detalle ? `${c.detalle} · ` : ''}
                      {c.email}
                    </span>
                  </span>
                  {cargando === c.email ? (
                    <Loader2 aria-hidden="true" className="h-4 w-4 shrink-0 animate-spin text-enlace" />
                  ) : actual ? (
                    <span className="shrink-0 text-xs font-bold text-enlace">Actual</span>
                  ) : null}
                </button>
              </li>
            )
          })}
        </ul>
      </div>
    </div>,
    document.body
  )
}
