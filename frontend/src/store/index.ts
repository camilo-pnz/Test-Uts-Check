import { create } from 'zustand'
import { persist } from 'zustand/middleware'
import type { User } from '../types'

export type AppTab = 'playground' | 'projects' | 'guide' | 'teacher'

/** Tema visual: crema (claro) u oscuro cálido. El alto contraste va aparte. */
export type AppTheme = 'claro' | 'oscuro'

export interface ToastMessage {
  id: string
  type: 'success' | 'error' | 'info'
  message: string
}

interface AppState {
  // Auth state
  token: string | null
  user: User | null
  login: (token: string, user: User) => void
  logout: () => void
  isAuthenticated: () => boolean

  // UI Navigation state
  activeTab: AppTab
  setActiveTab: (tab: AppTab) => void

  // Auth modal
  isAuthModalOpen: boolean
  authModalMode: 'login' | 'register'
  openAuthModal: (mode?: 'login' | 'register') => void
  closeAuthModal: () => void

  // Sprint 7: Accesibilidad & IA Modals
  highContrastMode: boolean
  toggleHighContrast: () => void
  theme: AppTheme
  toggleTheme: () => void
  /** Tamaño del texto: 1 es el normal; va de 0.9 a 1.3. */
  fontScale: number
  changeFontScale: (paso: number) => void
  darkMode: boolean
  toggleDarkMode: () => void

  isAIAssistantModalOpen: boolean
  aiAssistantInitialText: string
  aiAssistantInitialCriteria: string[]
  openAIAssistantModal: (initialText?: string, initialCriteria?: string[]) => void
  closeAIAssistantModal: () => void

  isShortcutsModalOpen: boolean
  openShortcutsModal: () => void
  closeShortcutsModal: () => void

  // Toast notifications
  toasts: ToastMessage[]
  addToast: (type: 'success' | 'error' | 'info', message: string) => void
  removeToast: (id: string) => void
}

export const useAppStore = create<AppState>()(
  persist(
    (set, get) => ({
      // Auth
      token: null,
      user: null,
      login: (token, user) => set({ token, user, isAuthModalOpen: false }),
      logout: () => set({ token: null, user: null }),
      isAuthenticated: () => !!get().token,

      // Navigation
      activeTab: 'playground',
      setActiveTab: (tab) => set({ activeTab: tab }),

      // Modal
      isAuthModalOpen: false,
      authModalMode: 'login',
      openAuthModal: (mode = 'login') =>
        set({ isAuthModalOpen: true, authModalMode: mode }),
      closeAuthModal: () => set({ isAuthModalOpen: false }),

      // Sprint 7: Accesibilidad & IA
      highContrastMode: false,
      toggleHighContrast: () =>
        set((state) => ({ highContrastMode: !state.highContrastMode })),

      theme: 'oscuro',
      toggleTheme: () =>
        set((state) => ({ theme: state.theme === 'claro' ? 'oscuro' : 'claro' })),

      fontScale: 1,
      changeFontScale: (paso) =>
        set((state) => ({
          fontScale: Math.min(1.3, Math.max(0.9, +(state.fontScale + paso).toFixed(2))),
        })),

      darkMode: true,
      toggleDarkMode: () => {},

      isAIAssistantModalOpen: false,
      aiAssistantInitialText: '',
      aiAssistantInitialCriteria: [],
      openAIAssistantModal: (initialText = '', initialCriteria = []) =>
        set({
          isAIAssistantModalOpen: true,
          aiAssistantInitialText: initialText,
          aiAssistantInitialCriteria: initialCriteria,
        }),
      closeAIAssistantModal: () =>
        set({
          isAIAssistantModalOpen: false,
          aiAssistantInitialText: '',
          aiAssistantInitialCriteria: [],
        }),

      isShortcutsModalOpen: false,
      openShortcutsModal: () => set({ isShortcutsModalOpen: true }),
      closeShortcutsModal: () => set({ isShortcutsModalOpen: false }),

      // Toasts
      toasts: [],
      addToast: (type, message) => {
        const id = Math.random().toString(36).substring(2, 9)
        set((state) => ({
          toasts: [...state.toasts, { id, type, message }],
        }))
        setTimeout(() => {
          get().removeToast(id)
        }, 4000)
      },
      removeToast: (id) =>
        set((state) => ({
          toasts: state.toasts.filter((t) => t.id !== id),
        })),
    }),
    {
      name: 'hu-check-auth',
      // v1: el tema por defecto pasó a ser el oscuro institucional
      version: 1,
      migrate: (persisted, version) =>
        (version < 1 ? { ...(persisted as object), theme: 'oscuro' } : persisted) as AppState,
      partialize: (state) => ({
        token: state.token,
        user: state.user,
        highContrastMode: state.highContrastMode,
        theme: state.theme,
        fontScale: state.fontScale,
      }),
    }
  )
)
