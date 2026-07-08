import React from 'react'
import Card from './Card'

export default function StatCard({ title, value, icon: Icon, trend }) {
  return (
    <Card variant="spotlight" className="p-6">
      <div className="flex items-start justify-between">
        <div>
          <p className="text-xs font-bold text-slate-400 uppercase tracking-widest mb-1">{title}</p>
          <h3 className="text-3xl font-black text-white tracking-tight">{value}</h3>
          
          {trend && (
            <p className={`text-xs font-bold mt-2 ${trend > 0 ? 'text-green-400' : 'text-red-400'}`}>
              {trend > 0 ? '+' : ''}{trend}% desde el mes pasado
            </p>
          )}
        </div>
        
        {Icon && (
          <div className="p-3 bg-cyan-500/10 rounded-xl border border-cyan-500/20">
            <Icon className="w-6 h-6 text-cyan-400" />
          </div>
        )}
      </div>
    </Card>
  )
}
