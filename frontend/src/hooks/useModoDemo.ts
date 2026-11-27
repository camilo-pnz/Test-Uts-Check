import { useQuery } from '@tanstack/react-query'
import { healthApi } from '../api'

/**
 * True si el backend tiene activo el modo demo (cuentas de 1 clic).
 * Comparte la consulta ['health'] con el indicador de conexión de la barra superior.
 */
export const useModoDemo = (): boolean => {
  const { data } = useQuery({
    queryKey: ['health'],
    queryFn: healthApi.check,
    refetchInterval: 15000,
    retry: 1,
  })
  return Boolean(data?.demo_mode)
}
