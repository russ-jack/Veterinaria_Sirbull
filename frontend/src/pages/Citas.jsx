import { useState, useEffect } from 'react'
import { useToast } from '../components/ui/ToastProvider'
import { TableSkeleton } from '../components/ui/Skeleton'
import api from '../api/axiosConfig'
import { Calendar as CalendarIcon, Clock, CheckCircle, XCircle, AlertCircle, Trash2, User, PawPrint, Plus } from 'lucide-react'
import { RoleGate } from '../components/RoleGate'
import PageHeader from '../components/ui/PageHeader'
import DataTable from '../components/ui/DataTable'
import Button from '../components/ui/Button'
import Modal from '../components/ui/Modal'
import Input from '../components/ui/Input'
import StatusBadge from '../components/ui/StatusBadge'

export default function Citas() {
  const toast = useToast();
  const [citas, setCitas] = useState([])
  const [clientes, setClientes] = useState([])
  const [loading, setLoading] = useState(true)
    
  const [showForm, setShowForm] = useState(false)
  const [newCita, setNewCita] = useState({ mascota_id: '', fecha_hora: '', motivo: '' })

  const fetchCitas = async () => {
    try {
      const res = await api.get('/api/citas')
      setCitas(res.data)
    } catch (err) {
      console.error(err)
    }
  }

  const fetchClientes = async () => {
    try {
      const res = await api.get('/api/clientes')
      setClientes(res.data)
    } catch (err) {
      console.error(err)
    }
  }

  const loadData = async () => {
    setLoading(true)
    await Promise.all([fetchCitas(), fetchClientes()])
    setLoading(false)
  }

  useEffect(() => {
    loadData()
  }, [])

  const handleCreateCita = async (e) => {
    e.preventDefault()
    try {
      const isoDate = new Date(newCita.fecha_hora).toISOString()
      await api.post('/api/citas', { ...newCita, fecha_hora: isoDate })
      setNewCita({ mascota_id: '', fecha_hora: '', motivo: '' })
      setShowForm(false)
      fetchCitas()
    } catch (err) {
      toast.error("Error al programar la cita. Verifica los datos.")
      setTimeout(() => toast.error(null), 3000)
    }
  }

  const updateEstado = async (id, estado) => {
    try {
      await api.put(`/api/citas/${id}/estado?estado=${estado}`)
      fetchCitas()
    } catch (err) {
      toast.error("Error al actualizar estado.")
      setTimeout(() => toast.error(null), 3000)
    }
  }

  const handleDeleteCita = async (id) => {
    if(!window.confirm("¿Estás seguro de eliminar esta cita?")) return;
    try {
      await api.delete(`/api/citas/${id}`)
      fetchCitas()
    } catch(err) {
      toast.error("Error al eliminar la cita.")
      setTimeout(() => toast.error(null), 3000)
    }
  }

  const allMascotas = clientes.flatMap(c => 
    c.mascotas.map(m => ({ ...m, propietario_nombre: c.nombre }))
  )

  const getMascotaInfo = (mascota_id) => {
    const m = allMascotas.find(masc => masc.id === mascota_id)
    return m ? m : { nombre: 'Desconocido', especie: '', propietario_nombre: 'Desconocido' }
  }

  const columns = [
    { 
      header: 'Fecha y Hora', 
      accessor: 'fecha_hora',
      render: (item) => {
        const dateObj = new Date(item.fecha_hora)
        return (
          <div className="font-bold flex items-center">
            <Clock className="w-4 h-4 mr-2 text-cyan-400" />
            {dateObj.toLocaleDateString()} {dateObj.toLocaleTimeString([], {hour: '2-digit', minute:'2-digit'})}
          </div>
        )
      }
    },
    { 
      header: 'Paciente', 
      accessor: 'mascota_id',
      render: (item) => {
        const mascotaInfo = getMascotaInfo(item.mascota_id)
        return (
          <div>
            <p className="font-bold text-white flex items-center">
              <PawPrint className="w-3 h-3 mr-1 text-cyan-400" /> {mascotaInfo.nombre} 
              <span className="text-xs text-slate-500 font-normal ml-1">({mascotaInfo.especie})</span>
            </p>
            <p className="text-xs text-slate-400 flex items-center mt-0.5">
              <User className="w-3 h-3 mr-1" /> Dueño: {mascotaInfo.propietario_nombre}
            </p>
          </div>
        )
      }
    },
    { header: 'Motivo', accessor: 'motivo' },
    { 
      header: 'Estado', 
      accessor: 'estado',
      render: (item) => <StatusBadge status={item.estado} />
    },
    { 
      header: 'Acciones', 
      accessor: 'acciones',
      render: (item) => {
        const isCompleted = item.estado === 'Completada' || item.estado === 'Completado'
        const isCancelled = item.estado === 'Cancelada'
        
        return (
          <div className="flex items-center space-x-2">
            {!isCompleted && !isCancelled && (
              <>
                <button onClick={() => updateEstado(item.id, 'Completada')} className="text-green-500 hover:text-green-400 bg-green-500/10 hover:bg-green-500/20 p-2 rounded-xl transition-colors" title="Marcar como Completada">
                  <CheckCircle className="w-4 h-4" />
                </button>
                <button onClick={() => updateEstado(item.id, 'Cancelada')} className="text-orange-500 hover:text-orange-400 bg-orange-500/10 hover:bg-orange-500/20 p-2 rounded-xl transition-colors" title="Cancelar Cita">
                  <XCircle className="w-4 h-4" />
                </button>
              </>
            )}
            <RoleGate allowedRoles={['Administrador', 'Veterinario']}>
              <button onClick={() => handleDeleteCita(item.id)} className="text-red-500 hover:text-red-400 bg-red-500/10 hover:bg-red-500/20 p-2 rounded-xl transition-colors" title="Eliminar Cita">
                <Trash2 className="w-4 h-4" />
              </button>
            </RoleGate>
          </div>
        )
      }
    }
  ]

  return (
    <div className="space-y-6 animate-fade-in-up">
      <PageHeader 
        title="Agenda de Citas" 
        description="Programación y seguimiento de pacientes"
        actions={
          <Button onClick={() => setShowForm(true)} variant="primary">
            <Plus className="w-4 h-4 mr-2" /> Nueva Cita
          </Button>
        }
      />

      
      <Modal isOpen={showForm} onClose={() => setShowForm(false)} title="Programar Nueva Cita" maxWidth="max-w-2xl">
        <form onSubmit={handleCreateCita} className="space-y-4">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-bold text-slate-400 uppercase tracking-widest mb-2">Paciente</label>
              <select 
                required
                value={newCita.mascota_id}
                onChange={e => setNewCita({...newCita, mascota_id: e.target.value})}
                className="w-full bg-black/50 border border-white/10 rounded-xl px-4 py-3 text-white focus:ring-1 focus:ring-cyan-500 outline-none transition-all"
              >
                <option value="" className="bg-slate-900">Selecciona un paciente...</option>
                {allMascotas.map(m => (
                  <option key={m.id} value={m.id} className="bg-slate-900">{m.nombre} (Dueño: {m.propietario_nombre})</option>
                ))}
              </select>
            </div>
            
            <Input 
              label="Fecha y Hora"
              type="datetime-local" 
              required
              value={newCita.fecha_hora}
              onChange={e => setNewCita({...newCita, fecha_hora: e.target.value})}
            />
            
            <div className="md:col-span-2">
              <Input 
                label="Motivo (Ej. Vacunación, Consulta)"
                type="text" 
                required
                value={newCita.motivo}
                onChange={e => setNewCita({...newCita, motivo: e.target.value})}
              />
            </div>
          </div>
          
          <div className="flex justify-end space-x-3 pt-4">
            <Button type="button" variant="ghost" onClick={() => setShowForm(false)}>Cancelar</Button>
            <Button type="submit" variant="primary">Agendar Cita</Button>
          </div>
        </form>
      </Modal>

      {loading ? (
        <TableSkeleton />
      ) : (
        <DataTable 
          columns={columns}
          data={citas}
          emptyMessage="No hay citas programadas"
        />
      )}
    </div>
  )
}
