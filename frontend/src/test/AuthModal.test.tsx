import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, fireEvent, waitFor } from '@testing-library/react'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { AuthModal } from '../components/AuthModal'
import { useAppStore } from '../store'

const salud = vi.hoisted(() => ({ demo_mode: false }))

vi.mock('../api', async (original) => ({
  ...(await original<typeof import('../api')>()),
  healthApi: {
    check: vi.fn(async () => ({ status: 'ok', version: '0.7.0', demo_mode: salud.demo_mode })),
  },
}))

function abrirRegistro() {
  useAppStore.setState({ isAuthModalOpen: true, authModalMode: 'register' })
  const queryClient = new QueryClient({ defaultOptions: { queries: { retry: false } } })
  return render(
    <QueryClientProvider client={queryClient}>
      <AuthModal />
    </QueryClientProvider>,
  )
}

describe('AuthModal (registro seguro, S1)', () => {
  beforeEach(() => {
    salud.demo_mode = false
    useAppStore.setState({ isAuthModalOpen: false })
  })

  it('no ofrece registrarse como administrador', () => {
    abrirRegistro()
    const opciones = Array.from(
      (screen.getByLabelText(/rol en el proyecto/i) as HTMLSelectElement).options,
    ).map((o) => o.value)
    expect(opciones).toEqual(['ESTUDIANTE', 'DOCENTE'])
  })

  it('pide el código de invitación solo al elegir Docente', () => {
    abrirRegistro()
    expect(screen.queryByLabelText(/código de invitación/i)).not.toBeInTheDocument()
    fireEvent.change(screen.getByLabelText(/rol en el proyecto/i), {
      target: { value: 'DOCENTE' },
    })
    expect(screen.getByLabelText(/código de invitación/i)).toBeInTheDocument()
  })

  it('no muestra accesos a cuentas demo en el login, ni siquiera en modo demo', async () => {
    salud.demo_mode = true
    abrirRegistro()
    // El login ya no consulta el modo demo: las cuentas de prueba solo se abren con el atajo oculto
    await waitFor(() => expect(screen.getByLabelText(/rol en el proyecto/i)).toBeInTheDocument())
    expect(screen.queryByText(/cuentas de prueba/i)).not.toBeInTheDocument()
    expect(screen.queryByText(/demo/i)).not.toBeInTheDocument()
    expect(screen.queryByText(/postgres/i)).not.toBeInTheDocument()
  })
})
