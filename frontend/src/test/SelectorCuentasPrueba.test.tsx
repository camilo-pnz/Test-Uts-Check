import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, fireEvent, waitFor, act } from '@testing-library/react'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { SelectorCuentasPrueba } from '../components/SelectorCuentasPrueba'
import { healthApi } from '../api'

const salud = vi.hoisted(() => ({ demo_mode: true }))

vi.mock('../api', async (original) => ({
  ...(await original<typeof import('../api')>()),
  healthApi: {
    check: vi.fn(async () => ({ status: 'ok', version: '0.8.0', demo_mode: salud.demo_mode })),
  },
}))

function montar() {
  const queryClient = new QueryClient({ defaultOptions: { queries: { retry: false } } })
  return render(
    <QueryClientProvider client={queryClient}>
      <SelectorCuentasPrueba />
    </QueryClientProvider>,
  )
}

// Espera a que el componente conozca el modo demo del backend y pulsa el atajo
const atajo = async () => {
  await waitFor(() => expect(healthApi.check).toHaveBeenCalled())
  await act(async () => {
    await new Promise((r) => setTimeout(r, 50))
  })
  act(() => {
    fireEvent.keyDown(window, { key: '-', code: 'Minus', ctrlKey: true, altKey: true })
  })
}

describe('Selector oculto de cuentas de prueba (Ctrl + Alt + «-»)', () => {
  beforeEach(() => {
    salud.demo_mode = true
    vi.mocked(healthApi.check).mockClear()
  })

  it('no muestra nada hasta usar el atajo', async () => {
    montar()
    await waitFor(() => expect(healthApi.check).toHaveBeenCalled())
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument()
  })

  it('con el atajo deja escoger entre alumno y docente, desglosados', async () => {
    montar()
    await waitFor(() => expect(healthApi.check).toHaveBeenCalled())
    await atajo()
    expect(await screen.findByRole('dialog')).toBeInTheDocument()
    expect(screen.getByRole('tab', { name: /alumno \(12\)/i })).toBeInTheDocument()
    expect(screen.getByText('Andrés Felipe Gómez')).toBeInTheDocument()
    fireEvent.click(screen.getByRole('tab', { name: /docente \(4\)/i }))
    expect(screen.getByText('Prof. Elena Valencia')).toBeInTheDocument()
    expect(screen.queryByText('Andrés Felipe Gómez')).not.toBeInTheDocument()
  })

  it('no hace nada si el backend no está en modo demo', async () => {
    salud.demo_mode = false
    montar()
    await waitFor(() => expect(healthApi.check).toHaveBeenCalled())
    await atajo()
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument()
  })
})
