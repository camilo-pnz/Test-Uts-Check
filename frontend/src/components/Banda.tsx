import React from 'react'
import { BANDAS, type Banda } from './bandas'

/** Insignia de banda. Con `puntaje` muestra el número en lugar del nombre. */
export const Chip: React.FC<{ banda: Banda; puntaje?: number }> = ({ banda, puntaje }) => {
  const { nombre, chip, Icono } = BANDAS[banda]
  return (
    <span
      className={`inline-flex items-center gap-1.5 whitespace-nowrap rounded-full border-tema border-current px-2.5 py-0.5 font-heading text-[0.8125rem] font-bold leading-5 tracking-normal ${chip}`}
    >
      <Icono aria-hidden="true" className="h-3.5 w-3.5" />
      {puntaje === undefined ? (
        nombre
      ) : (
        <>
          <span className="lining-nums tabular-nums">{puntaje.toFixed(0)}</span>
          <span className="sr-only">puntos, {nombre}</span>
        </>
      )}
    </span>
  )
}
