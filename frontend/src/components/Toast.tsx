import React from 'react'
import { useAppStore } from '../store'
import { CheckCircle2, AlertCircle, Info, X } from 'lucide-react'

export const ToastContainer: React.FC = () => {
  const { toasts, removeToast } = useAppStore()

  if (toasts.length === 0) return null

  return (
    <div className="fixed bottom-6 right-6 z-50 flex flex-col gap-2 pointer-events-none">
      {toasts.map((toast) => (
        <div
          key={toast.id}
          className={`pointer-events-auto flex items-center gap-3 px-4 py-3 rounded-xl border shadow-[0_15px_30px_rgba(0,0,0,0.8)] backdrop-blur-md transition-all duration-300 animate-slide-in font-sans ${
            toast.type === 'success'
              ? 'bg-hoja border-l-4 border-l-enlace border-linea text-tinta shadow-[0_0_20px_rgba(195,215,48,0.15)]'
              : toast.type === 'error'
              ? 'bg-hoja border-l-4 border-l-rose-500 border-linea text-tinta'
              : 'bg-hoja border-l-4 border-l-enlace border-linea text-tinta'
          }`}
        >
          {toast.type === 'success' && <CheckCircle2 className="w-5 h-5 text-enlace shrink-0" />}
          {toast.type === 'error' && <AlertCircle className="w-5 h-5 text-rose-500 shrink-0" />}
          {toast.type === 'info' && <Info className="w-5 h-5 text-enlace shrink-0" />}
          
          <span className="text-xs font-bold font-heading">{toast.message}</span>

          <button
            onClick={() => removeToast(toast.id)}
            className="ml-2 text-tinta-suave hover:text-tinta transition-colors"
          >
            <X className="w-4 h-4" />
          </button>
        </div>
      ))}
    </div>
  )
}
