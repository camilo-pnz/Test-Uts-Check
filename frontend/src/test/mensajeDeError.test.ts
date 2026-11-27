import { describe, it, expect } from 'vitest'
import { AxiosError, AxiosHeaders } from 'axios'
import { mensajeDeError } from '../api/client'

const errorConDetalle = (status: number, detail: unknown): AxiosError =>
  new AxiosError('fallo', 'ERR_BAD_REQUEST', undefined, undefined, {
    data: { detail },
    status,
    statusText: '',
    headers: {},
    config: { headers: new AxiosHeaders() },
  })

describe('mensajeDeError', () => {
  it('usa el detail cuando es un texto', () => {
    expect(mensajeDeError(errorConDetalle(403, 'Sin permiso.'), 'defecto')).toBe('Sin permiso.')
  })

  it('en un 422 de validación muestra el motivo sin el prefijo técnico', () => {
    const err = errorConDetalle(422, [{ msg: 'Value error, La banda contradice el puntaje.' }])
    expect(mensajeDeError(err, 'defecto')).toBe('La banda contradice el puntaje.')
  })

  it('nunca muestra objetos: cae en el texto por defecto', () => {
    expect(mensajeDeError(errorConDetalle(422, { code: 'X' }), 'defecto')).toBe('defecto')
    expect(mensajeDeError(new Error('red caída'), 'defecto')).toBe('defecto')
    expect(mensajeDeError(undefined, 'defecto')).toBe('defecto')
  })
})
