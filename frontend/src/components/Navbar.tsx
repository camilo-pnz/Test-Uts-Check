import React from 'react'
import { useQuery } from '@tanstack/react-query'
import { healthApi } from '../api'
import { useAppStore, AppTab } from '../store'
import { LogOut, MessageSquareText, Sparkles } from 'lucide-react'

const ROLES: Record<string, string> = {
  ADMIN: 'Administrador',
  DOCENTE: 'Docente',
  ESTUDIANTE: 'Estudiante',
}

export const Navbar: React.FC = () => {
  const {
    activeTab,
    setActiveTab,
    user,
    isAuthenticated,
    logout,
    openAuthModal,
    addToast,
    openAIAssistantModal,
  } = useAppStore()

  // Monitoreo de salud del backend
  const { data: health, isError } = useQuery({
    queryKey: ['health'],
    queryFn: healthApi.check,
    refetchInterval: 15000,
    retry: 1,
  })
  // Led de la base de datos: verde si responde, rojo si no (o si el servidor no contesta)
  const bdActiva = Boolean(health) && !isError && health?.base_datos === 'activa'

  const isTeacherOrAdmin = user?.role === 'DOCENTE' || user?.role === 'ADMIN'

  const navItems: { id: AppTab; label: string; corto: string }[] = [
    { id: 'playground', label: 'Constructor', corto: 'Constructor' },
    { id: 'projects', label: 'Producto Backlog', corto: 'Backlog' },
    ...(isTeacherOrAdmin
      ? [{ id: 'teacher' as AppTab, label: 'Panel docente', corto: 'Docente' }]
      : []),
    { id: 'guide', label: 'Guía INVEST', corto: 'Guía' },
  ]

  const handleLogout = () => {
    logout()
    addToast('info', 'Cerraste la sesión.')
  }

  const botonCabecera =
    'inline-flex min-h-[40px] shrink-0 items-center gap-2 rounded-lg px-2.5 font-heading text-sm font-semibold text-tinta-suave transition-colors duration-200 hover:text-enlace'

  // Igual que en uts.edu.co: el apartado activo se subraya con verde limón
  const pestana = (item: (typeof navItems)[number], movil: boolean) => {
    const activa = activeTab === item.id
    return (
      <button
        key={item.id}
        id={movil ? undefined : `nav-${item.id}`}
        type="button"
        onClick={() => setActiveTab(item.id)}
        aria-current={activa ? 'page' : undefined}
        className={`relative shrink-0 whitespace-nowrap px-3 font-heading text-[0.9375rem] transition-colors duration-200 ${
          movil ? 'h-12' : 'h-[72px]'
        } ${activa ? 'font-bold text-tinta' : 'font-semibold text-tinta-suave hover:text-enlace'}`}
      >
        {movil ? item.corto : item.label}
        {activa && (
          <span aria-hidden="true" className="absolute inset-x-3 bottom-0 h-[3px] bg-limon" />
        )}
      </button>
    )
  }

  return (
    <header className="cabecera sticky top-0 z-40 w-full border-b-tema border-linea bg-cabecera text-tinta">
      <div className="mx-auto flex h-[72px] max-w-[1280px] items-center gap-3 px-4 sm:gap-6 sm:px-6 lg:px-8">
        <button
          type="button"
          onClick={() => setActiveTab('playground')}
          title="Ir al constructor"
          aria-label="HU-CHECK UTS, ir al constructor"
          className="shrink-0 rounded-md"
        >
          <img
            src="/logo-uts.svg"
            alt="Unidades Tecnológicas de Santander"
            className="logo-uts block h-10 w-auto sm:h-12"
          />
        </button>

        <nav aria-label="Secciones" className="hidden items-stretch lg:flex">
          {navItems.map((item) => pestana(item, false))}
        </nav>

        <div className="ml-auto flex min-w-0 items-center gap-1 sm:gap-2">
          <span
            id="led-base-datos"
            role="status"
            title={bdActiva ? 'Base de datos activa' : 'Base de datos inactiva o sin conexión'}
            className="flex shrink-0 items-center px-2"
          >
            {/* Solo el punto, sutil: el estado va en el tooltip y para lectores de pantalla */}
            <span
              aria-hidden="true"
              className={`h-2 w-2 shrink-0 rounded-full ${
                bdActiva
                  ? 'bg-[#22c55e] shadow-[0_0_4px_rgba(34,197,94,0.45)]'
                  : 'bg-[#ef4444] shadow-[0_0_4px_rgba(239,68,68,0.45)]'
              }`}
            />
            <span className="sr-only">{bdActiva ? 'Base de datos activa' : 'Base de datos inactiva'}</span>
          </span>

          {/* Formulario de opinión: solo si el backend tiene configurado FEEDBACK_FORM_URL */}
          {health?.formulario_opinion?.startsWith('https://') && (
            <a
              id="btn-nav-opinion"
              href={health.formulario_opinion}
              target="_blank"
              rel="noopener noreferrer"
              title="Danos tu opinión (encuesta anónima)"
              className={botonCabecera}
            >
              <MessageSquareText aria-hidden="true" className="h-4 w-4" />
              <span className="hidden xl:inline">Danos tu opinión</span>
              <span className="sr-only xl:hidden">Danos tu opinión (encuesta anónima)</span>
            </a>
          )}

          <button
            id="btn-nav-ai-assistant"
            type="button"
            onClick={() => openAIAssistantModal()}
            title="Abrir el asistente de IA (Alt+I)"
            className={`${botonCabecera} max-sm:hidden`}
          >
            <Sparkles aria-hidden="true" className="h-4 w-4" />
            <span className="hidden xl:inline">Asistente</span>
            <span className="sr-only xl:hidden">Asistente de IA</span>
          </button>

          {isAuthenticated() && user ? (
            <div className="ml-1 flex items-center gap-1 border-l-tema border-linea pl-2 sm:gap-2 sm:pl-4">
              <div className="hidden flex-col text-right leading-tight sm:flex">
                <span className="max-w-[160px] truncate font-heading text-sm font-bold text-tinta">
                  {user.full_name}
                </span>
                <span className="text-sm text-tinta-suave">{ROLES[user.role] ?? user.role}</span>
              </div>
              <button
                id="btn-logout"
                type="button"
                onClick={handleLogout}
                aria-label="Cerrar sesión"
                title="Cerrar sesión"
                className={botonCabecera}
              >
                <LogOut aria-hidden="true" className="h-4 w-4" />
              </button>
            </div>
          ) : (
            <div className="ml-1 flex items-center gap-2 sm:gap-3">
              <button
                id="btn-login-open"
                type="button"
                onClick={() => openAuthModal('login')}
                className="boton-secundario max-sm:hidden"
              >
                Ingresar
              </button>
              <button
                id="btn-register-open"
                type="button"
                onClick={() => openAuthModal('register')}
                className="boton-primario"
              >
                Crear cuenta
              </button>
            </div>
          )}
        </div>
      </div>

      <nav
        aria-label="Secciones"
        className="flex items-stretch overflow-x-auto border-t-tema border-linea px-1 lg:hidden"
      >
        {navItems.map((item) => pestana(item, true))}
      </nav>
    </header>
  )
}
