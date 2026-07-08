import React from 'react'

export default function StatusBadge({ status, className = '' }) {
  // Configuración de colores según el estado
  // Ajustable a las necesidades específicas (Pendiente, Completado, Cancelado, etc)
  const configs = {
    'pendiente': { bg: 'bg-yellow-500/10', text: 'text-yellow-400', border: 'border-yellow-500/20', dot: 'bg-yellow-500' },
    'completada': { bg: 'bg-green-500/10', text: 'text-green-400', border: 'border-green-500/20', dot: 'bg-green-500' },
    'completado': { bg: 'bg-green-500/10', text: 'text-green-400', border: 'border-green-500/20', dot: 'bg-green-500' },
    'cancelada': { bg: 'bg-red-500/10', text: 'text-red-400', border: 'border-red-500/20', dot: 'bg-red-500' },
    'default': { bg: 'bg-slate-500/10', text: 'text-slate-400', border: 'border-slate-500/20', dot: 'bg-slate-500' },
  }

  const normalizedStatus = (status || '').toLowerCase()
  const config = configs[normalizedStatus] || configs.default

  return (
    <span className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium border ${config.bg} ${config.text} ${config.border} ${className}`}>
      <span className={`w-1.5 h-1.5 rounded-full mr-1.5 ${config.dot}`}></span>
      {status || 'Desconocido'}
    </span>
  )
}
