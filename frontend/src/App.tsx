import { useState, useEffect } from 'react'
import { Navbar } from './components/Navbar'
import { PlaygroundView } from './components/PlaygroundView'
import { ProjectsView } from './components/ProjectsView'
import { TeacherDashboard } from './components/TeacherDashboard'
import { GuideView } from './components/GuideView'
import { AuthModal } from './components/AuthModal'
import { AIAssistantModal } from './components/AIAssistantModal'
import { AccessibilityShortcutsModal } from './components/AccessibilityShortcutsModal'
import { FloatingAccessibility } from './components/FloatingAccessibility'
import { ToastContainer } from './components/Toast'
import { SecurityBlockModal } from './components/SecurityBlockModal'
import { SelectorCuentasPrueba } from './components/SelectorCuentasPrueba'
import { useAppStore } from './store'

export default function App() {
  const {
    activeTab,
    setActiveTab,
    highContrastMode,
    toggleHighContrast,
    theme,
    toggleTheme,
    fontScale,
    openAIAssistantModal,
    openShortcutsModal,
    isShortcutsModalOpen,
    closeShortcutsModal,
    user,
  } = useAppStore()
  const [storyDraft, setStoryDraft] = useState<{ text: string; criteria?: string[] } | null>(null)

  const isTeacherOrAdmin = user?.role === 'DOCENTE' || user?.role === 'ADMIN'

  // Si el usuario cambia de rol o intenta acceder directamente a docente sin permisos, redirigir a playground
  useEffect(() => {
    if (activeTab === 'teacher' && !isTeacherOrAdmin) {
      setActiveTab('playground')
    }
  }, [activeTab, isTeacherOrAdmin, setActiveTab])

  // Tema (oscuro institucional o claro) y alto contraste se aplican en <html> para que
  // también los hereden los portales y la barra de desplazamiento.
  useEffect(() => {
    const root = document.documentElement
    if (theme === 'oscuro') {
      root.setAttribute('data-theme', 'oscuro')
    } else {
      root.removeAttribute('data-theme')
    }
  }, [theme])

  // Tamaño del texto elegido en el botón de accesibilidad
  useEffect(() => {
    document.documentElement.style.setProperty('--escala', String(fontScale))
  }, [fontScale])

  useEffect(() => {
    const root = document.documentElement
    const body = document.body
    if (highContrastMode) {
      root.classList.add('high-contrast')
      body.classList.add('high-contrast')
    } else {
      root.classList.remove('high-contrast')
      body.classList.remove('high-contrast')
    }
  }, [highContrastMode])

  // ─── Atajos de Teclado Globales (WCAG 2.1 AA) ─────────────────────────────
  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      // Si el usuario presiona Alt combinado con teclas de navegación
      if (e.altKey) {
        if (e.key === '1') {
          e.preventDefault()
          setActiveTab('playground')
        } else if (e.key === '2') {
          e.preventDefault()
          setActiveTab('projects')
        } else if (e.key === '3') {
          e.preventDefault()
          if (isTeacherOrAdmin) {
            setActiveTab('teacher')
          }
        } else if (e.key === '4') {
          e.preventDefault()
          setActiveTab('guide')
        } else if (e.key.toLowerCase() === 'h') {
          e.preventDefault()
          toggleHighContrast()
        } else if (e.key.toLowerCase() === 't') {
          e.preventDefault()
          toggleTheme()
        } else if (e.key.toLowerCase() === 'i') {
          e.preventDefault()
          openAIAssistantModal()
        } else if (e.key.toLowerCase() === 'k') {
          e.preventDefault()
          if (isShortcutsModalOpen) {
            closeShortcutsModal()
          } else {
            openShortcutsModal()
          }
        }
      }
    }

    window.addEventListener('keydown', handleKeyDown)
    return () => window.removeEventListener('keydown', handleKeyDown)
  }, [
    setActiveTab,
    toggleHighContrast,
    toggleTheme,
    openAIAssistantModal,
    openShortcutsModal,
    closeShortcutsModal,
    isShortcutsModalOpen,
    isTeacherOrAdmin,
  ])

  const handleSaveToProject = (draft: { text: string; criteria?: string[] }) => {
    setStoryDraft(draft)
    setActiveTab('projects')
  }

  // Las vistas que todavía no se migran a la identidad UTS conservan su aspecto
  // anterior dentro de .legacy-dark.
  const esVistaAnterior = activeTab === 'guide'

  return (
    <div className="min-h-screen flex flex-col bg-papel text-tinta font-ui">
      <Navbar />

      <main className="flex-1 flex flex-col">
        {activeTab === 'playground' && (
          <PlaygroundView onSaveToProject={handleSaveToProject} />
        )}
        {activeTab === 'projects' && <ProjectsView initialStoryDraft={storyDraft} />}
        {activeTab === 'teacher' && isTeacherOrAdmin && <TeacherDashboard />}
        {esVistaAnterior && (
          <div className="legacy-dark dark flex-1 bg-papel pb-16">
            {activeTab === 'guide' && <GuideView />}
          </div>
        )}
      </main>

      <footer className="border-t-tema border-linea bg-pie text-sobre-bosque-suave">
        <div className="mx-auto flex max-w-[1280px] flex-wrap items-center gap-x-9 gap-y-2 px-4 py-7 pl-20 text-[0.9375rem] sm:px-6 sm:pl-24 lg:px-8 lg:pl-24">
          <b className="font-heading text-[1.0625rem] font-extrabold text-tinta">HU-CHECK UTS</b>
          <span>Versión 0.8.0 · Sprint 8</span>
          <span>Trabajo de Grado · Unidades Tecnológicas de Santander</span>
        </div>
      </footer>

      <FloatingAccessibility />

      {/* Modales y avisos globales: aún con el aspecto anterior */}
      <div className="legacy-dark dark contents">
        <AuthModal />
        <AIAssistantModal
          onApplyImprovedStory={(improvedText, suggestedCriteria) => {
            handleSaveToProject({ text: improvedText, criteria: suggestedCriteria })
          }}
        />
        <AccessibilityShortcutsModal />
        <ToastContainer />
        <SecurityBlockModal />
        {/* Oculto: Ctrl + Alt + «-» abre las cuentas de prueba (solo con modo demo) */}
        <SelectorCuentasPrueba />
      </div>
    </div>
  )
}
