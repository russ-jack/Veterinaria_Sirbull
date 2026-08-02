import React, { useEffect, useState } from 'react'
import { Calendar } from 'lucide-react'
import api from '../api/axiosConfig'
import StatCard from '../components/ui/StatCard'
import DataTable from '../components/ui/DataTable'
import PageHeader from '../components/ui/PageHeader'

export default function Dashboard() {
  const [stats, setStats] = useState({ citas_hoy: 0, vacunas_pendientes: 0, alertas_stock: 0 })
  const [citas, setCitas] = useState([])
  const [recordatorios, setRecordatorios] = useState([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    const fetchData = async () => {
      try {
        const [statsRes, citasRes, recRes] = await Promise.all([
          api.get('/api/stats'),
          api.get('/api/citas/proximas'),
          api.get('/api/recordatorios')
        ])
        setStats(statsRes.data)
        setCitas(citasRes.data)
        setRecordatorios(recRes.data)
      } catch (error) {
        console.error("Error fetching data from backend", error)
      } finally {
        setLoading(false)
      }
    }
    fetchData()
  }, [])

  if (loading) {
    return (
      <div className="flex items-center justify-center h-full">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-indigo-500"></div>
      </div>
    )
  }

  const citasColumns = [
    { header: 'Hora', accessor: 'hora' },
    { header: 'Paciente (Mascota)', accessor: 'mascota', render: (item) => <span className="text-indigo-600 font-bold">{item.mascota}</span> },
    { header: 'Propietario', accessor: 'propietario' },
    { header: 'Motivo', accessor: 'motivo' },
    { header: 'Estado', accessor: 'estado', render: (item) => (
      <span className="bg-amber-50 text-amber-600 px-3 py-1 rounded-full text-xs font-bold border border-amber-200">
        {item.estado}
      </span>
    )}
  ]

  const recColumns = [
    { header: 'Próxima Dosis', accessor: 'proxima_dosis', render: (item) => {
        const isOverdue = new Date(item.proxima_dosis) < new Date()
        return (
          <span className={`font-bold px-3 py-1 rounded-full text-xs border ${isOverdue ? 'bg-rose-50 text-rose-600 border-rose-200' : 'bg-orange-500/10 text-orange-400 border-orange-500/20'}`}>
            {new Date(item.proxima_dosis).toLocaleDateString()} {isOverdue && "(Vencida)"}
          </span>
        )
      }
    },
    { header: 'Vacuna', accessor: 'tipo', render: (item) => <span className="font-bold text-slate-900">{item.tipo}</span> },
    { header: 'Paciente', accessor: 'mascota_nombre', render: (item) => <span className="text-indigo-600 font-bold">{item.mascota_nombre}</span> },
    { header: 'Propietario / Teléfono', accessor: 'cliente_nombre', render: (item) => (
        <span>{item.cliente_nombre} - <span className="font-mono text-xs text-slate-400 ml-1">{item.cliente_telefono}</span></span>
    )}
  ]

  return (
    <div className="animate-fade-in-up">
      <PageHeader 
        title="Panel de Control" 
        description="Resumen de operaciones del día (Conectado al Backend)"
      />

      {/* Stats Grid */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-6 mb-8">
        <StatCard title="Citas de Hoy" value={stats.citas_hoy} trend={5} />
        <StatCard title="Vacunas Pendientes" value={stats.vacunas_pendientes} trend={-2} />
        <StatCard title="Alertas de Stock" value={stats.alertas_stock} trend={12} />
      </div>

      <div className="grid lg:grid-cols-2 gap-8 mb-8">
        {/* Recent Activity */}
        <div className="flex flex-col gap-4">
          <h3 className="text-lg font-bold text-slate-900 flex items-center">
            Próximas Citas
          </h3>
          <DataTable 
            columns={citasColumns}
            data={citas}
            emptyMessage="No hay citas próximas"
          />
        </div>

        {/* Recordatorios de Vacunación */}
        <div className="flex flex-col gap-4">
          <h3 className="text-lg font-bold text-slate-900 flex items-center">
            <Calendar className="w-5 h-5 mr-2 text-orange-400" />
            Alertas de Vacunación
          </h3>
          <DataTable 
            columns={recColumns}
            data={recordatorios}
            emptyMessage="No hay vacunas próximas a vencer"
            keyExtractor={(item) => item.vacuna_id}
          />
        </div>
      </div>
    </div>
  )
}
