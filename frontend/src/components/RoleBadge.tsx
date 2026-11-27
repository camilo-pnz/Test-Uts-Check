import React from 'react'

interface Props {
  role?: string | null
  label?: string
  className?: string
}

/** Distintivo según el rol de quien creó o editó una historia. */
export const RoleBadge: React.FC<Props> = ({ role, label, className = '' }) => {
  const esDocente = role === 'DOCENTE' || role === 'ADMIN'
  const estilo = esDocente
    ? 'bg-ocre-fondo text-ocre border-current'
    : 'bg-hueco text-tinta border-linea-fuerte'
  const texto = label ?? (esDocente ? 'Docente' : 'Estudiante')
  return (
    <span
      className={`inline-flex items-center gap-1 whitespace-nowrap rounded-full border-tema px-2 py-0.5 font-heading text-xs font-bold ${estilo} ${className}`}
    >
      {texto}
    </span>
  )
}
