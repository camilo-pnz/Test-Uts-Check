import { describe, it, expect, beforeEach } from 'vitest'
import { renderHook } from '@testing-library/react'
import { useExigirSesion } from '../hooks/useExigirSesion'
import { useAppStore } from '../store'

describe('useExigirSesion (asistente IA con sesión, S11)', () => {
  beforeEach(() => {
    useAppStore.setState({ token: null, user: null, isAuthModalOpen: false, toasts: [] })
  })

  it('sin sesión avisa, abre el inicio de sesión y bloquea la acción', () => {
    const { result } = renderHook(() => useExigirSesion())
    expect(result.current('Inicia sesión para usar el asistente de IA.')).toBe(false)
    const estado = useAppStore.getState()
    expect(estado.isAuthModalOpen).toBe(true)
    expect(estado.toasts[estado.toasts.length - 1]?.message).toMatch(/inicia sesión/i)
  })

  it('con sesión deja continuar sin abrir nada', () => {
    useAppStore.setState({ token: 'jwt-de-prueba' })
    const { result } = renderHook(() => useExigirSesion())
    expect(result.current('motivo')).toBe(true)
    expect(useAppStore.getState().isAuthModalOpen).toBe(false)
  })
})
