import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen } from '@testing-library/react'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { Navbar } from '../components/Navbar'

const salud = vi.hoisted(() => ({ base_datos: 'activa' as 'activa' | 'inactiva' }))

vi.mock('../api', async (original) => ({
  ...(await original<typeof import('../api')>()),
  healthApi: {
    check: vi.fn(async () => ({ status: 'ok', version: '0.8.0', base_datos: salud.base_datos })),
  },
}))

function montar() {
  const queryClient = new QueryClient({ defaultOptions: { queries: { retry: false } } })
  return render(
    <QueryClientProvider client={queryClient}>
      <Navbar />
    </QueryClientProvider>,
  )
}

describe('Led de la base de datos en la barra superior', () => {
  beforeEach(() => {
    salud.base_datos = 'activa'
  })

  it('ya no muestra el botón de sprints', () => {
    montar()
    expect(screen.queryByRole('button', { name: /sprint/i })).not.toBeInTheDocument()
  })

  it('muestra «Base de datos activa» cuando el backend la reporta activa', async () => {
    montar()
    expect(await screen.findAllByText('Base de datos activa')).not.toHaveLength(0)
    const punto = document.querySelector('#led-base-datos [aria-hidden="true"]')
    expect(punto?.className).toContain('bg-[#22c55e]')
  })

  it('muestra «Base de datos inactiva» cuando no responde', async () => {
    salud.base_datos = 'inactiva'
    montar()
    expect(await screen.findAllByText('Base de datos inactiva')).not.toHaveLength(0)
    const punto = document.querySelector('#led-base-datos [aria-hidden="true"]')
    expect(punto?.className).toContain('bg-[#ef4444]')
  })
})
