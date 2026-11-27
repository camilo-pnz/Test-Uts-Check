import { useAppStore } from '../store'

/**
 * Devuelve una función que comprueba la sesión antes de una acción que la exige
 * (p. ej. el asistente de IA). Si no hay sesión, avisa y abre el inicio de sesión.
 */
export const useExigirSesion = (): ((motivo: string) => boolean) => {
  const { isAuthenticated, openAuthModal, addToast } = useAppStore()
  return (motivo: string) => {
    if (isAuthenticated()) return true
    addToast('info', motivo)
    openAuthModal('login')
    return false
  }
}
