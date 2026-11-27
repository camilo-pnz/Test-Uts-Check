import { describe, it, expect } from 'vitest'
import { render, screen, within } from '@testing-library/react'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import App from '../App'

function renderWithProviders(ui: React.ReactElement) {
  const queryClient = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  })
  return render(
    <QueryClientProvider client={queryClient}>{ui}</QueryClientProvider>,
  )
}

describe('App', () => {
  it('muestra el título HU-CHECK UTS', () => {
    renderWithProviders(<App />)
    expect(screen.getByText('HU-CHECK UTS')).toBeInTheDocument()
  })

  it('muestra el botón de evaluar historia', () => {
    renderWithProviders(<App />)
    expect(screen.getByRole('button', { name: /evaluar historia/i })).toBeInTheDocument()
  })

  // Sprint 8 (correcciones del Scrum Master): nombres de las pestañas y alcance declarado
  it('nombra las pestañas Constructor y Producto Backlog', () => {
    renderWithProviders(<App />)
    const secciones = screen.getAllByRole('navigation', { name: 'Secciones' })[0]
    expect(within(secciones).getByRole('button', { name: 'Constructor' })).toBeInTheDocument()
    expect(within(secciones).getByRole('button', { name: 'Producto Backlog' })).toBeInTheDocument()
    expect(within(secciones).queryByRole('button', { name: 'Evaluador' })).toBeNull()
    expect(within(secciones).queryByRole('button', { name: /proyectos y épicas/i })).toBeNull()
  })

  it('declara qué hace y qué no hace el Constructor', () => {
    renderWithProviders(<App />)
    expect(
      screen.getByRole('heading', { name: 'Qué hace y qué no hace el Constructor' })
    ).toBeInTheDocument()
    expect(screen.getByText(/No reemplaza la nota del docente/)).toBeInTheDocument()
  })
})
