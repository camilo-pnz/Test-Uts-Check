import { AlertCircle, CheckCircle2, XCircle } from 'lucide-react'

// Bandas de calidad: color, ícono y nombre (nunca solo color).

export type Banda = 'aprobada' | 'revision' | 'rechazada'

export const BANDAS: Record<
  Banda,
  { nombre: string; chip: string; texto: string; barra: string; Icono: typeof CheckCircle2 }
> = {
  aprobada: {
    nombre: 'Aprobada',
    chip: 'bg-oliva-fondo text-oliva',
    texto: 'text-oliva',
    barra: 'bg-oliva',
    Icono: CheckCircle2,
  },
  revision: {
    nombre: 'Revisión',
    chip: 'bg-ocre-fondo text-ocre',
    texto: 'text-ocre',
    barra: 'bg-ocre',
    Icono: AlertCircle,
  },
  rechazada: {
    nombre: 'Rechazada',
    chip: 'bg-arcilla-fondo text-arcilla',
    texto: 'text-arcilla',
    barra: 'bg-arcilla',
    Icono: XCircle,
  },
}

export const bandaDePuntaje = (puntaje: number): Banda =>
  puntaje >= 80 ? 'aprobada' : puntaje >= 60 ? 'revision' : 'rechazada'

export const bandaDeTexto = (texto: string): Banda => {
  const t = (texto || '').toLowerCase()
  return t.includes('aprob') ? 'aprobada' : t.includes('revis') ? 'revision' : 'rechazada'
}
