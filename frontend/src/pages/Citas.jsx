import { useState, useEffect } from 'react'
import api from '../api/axiosConfig'
import { Calendar as CalendarIcon, Clock, CheckCircle, XCircle, AlertCircle, Trash2, User, PawPrint } from 'lucide-react'
import { RoleGate } from '../components/RoleGate'

export default function Citas() {
  const [citas, setCitas] = useState([])
  const [clientes, setClientes] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)
  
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
      setError("Error al programar la cita. Verifica los datos.")
      setTimeout(() => setError(null), 3000)
    }
  }

  const updateEstado = async (id, estado) => {
    try {
      await api.put(`/api/citas/${id}/estado?estado=${estado}`)
      fetchCitas()
    } catch (err) {
      setError("Error al actualizar estado.")
      setTimeout(() => setError(null), 3000)
    }
  }

  const handleDeleteCita = async (id) => {
    if(!window.confirm("¿Estás seguro de eliminar esta cita?")) return;
    try {
      await api.delete(`/api/citas/${id}`)
      fetchCitas()
    } catch(err) {
      setError("Error al eliminar la cita.")
      setTimeout(() => setError(null), 3000)
    }
  }

  const allMascotas = clientes.flatMap(c => 
    c.mascotas.map(m => ({ ...m, propietario_nombre: c.nombre }))
  )

  const getMascotaInfo = (mascota_id) => {
    const m = allMascotas.find(masc => masc.id === mascota_id)
    return m ? m : { nombre: 'Desconocido', especie: '', propietario_nombre: 'Desconocido' }
  }

  return (
    <div className="space-y-6 relative z-10">
      <div className="flex justify-between items-center">
        <div>
          <h2 className="text-3xl font-bold text-gray-800 flex items-center">
            <CalendarIcon className="w-8 h-8 mr-3 text-clinical-blue drop-shadow-sm" />
            Agenda de Citas
          </h2>
          <p className="text-gray-500 mt-1">Programación y seguimiento de pacientes</p>
        </div>
        <button 
          onClick={() => setShowForm(!showForm)}
          className="btn-3d flex items-center"
        >
          + Nueva Cita
        </button>
      </div>

      {error && (
        <div className="bg-red-50 text-red-600 p-4 rounded-xl flex items-center border border-red-100 shadow-sm">
          <AlertCircle className="w-5 h-5 mr-2" />
          {error}
        </div>
      )}

      {showForm && (
        <div className="glass-panel p-6">
          <h3 className="text-lg font-bold text-gray-800 mb-4 drop-shadow-sm">Programar Nueva Cita</h3>
          <form onSubmit={handleCreateCita} className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <select 
              required
              value={newCita.mascota_id}
              onChange={e => setNewCita({...newCita, mascota_id: e.target.value})}
              className="input-3d"
            >
              <option value="">Selecciona un paciente...</option>
              {allMascotas.map(m => (
                <option key={m.id} value={m.id}>{m.nombre} (Dueño: {m.propietario_nombre})</option>
              ))}
            </select>
            
            <input 
              type="datetime-local" 
              required
              value={newCita.fecha_hora}
              onChange={e => setNewCita({...newCita, fecha_hora: e.target.value})}
              className="input-3d"
            />
            
            <input 
              type="text" 
              placeholder="Motivo (Ej. Vacunación, Consulta)"
              required
              value={newCita.motivo}
              onChange={e => setNewCita({...newCita, motivo: e.target.value})}
              className="input-3d"
            />
            
            <div className="md:col-span-3 flex justify-end space-x-2 mt-2">
              <button type="button" onClick={() => setShowForm(false)} className="px-4 py-2 text-gray-500 hover:text-gray-700 font-medium">Cancelar</button>
              <button type="submit" className="btn-3d">Agendar Cita</button>
            </div>
          </form>
        </div>
      )}

      {loading ? (
        <div className="flex justify-center p-12"><div className="animate-spin rounded-full h-12 w-12 border-b-2 border-clinical-blue"></div></div>
      ) : citas.length === 0 ? (
        <div className="glass-panel p-12 text-center text-gray-500">
          <CalendarIcon className="w-12 h-12 mx-auto mb-3 text-gray-300 drop-shadow-sm" />
          <p className="text-lg font-medium">No hay citas programadas.</p>
        </div>
      ) : (
        <div className="glass-panel overflow-hidden relative z-0">
          <table className="w-full text-left">
            <thead className="bg-gray-50/50 text-gray-600 text-sm uppercase tracking-wider">
              <tr>
                <th className="p-4">Fecha y Hora</th>
                <th className="p-4">Paciente</th>
                <th className="p-4">Motivo</th>
                <th className="p-4">Estado</th>
                <th className="p-4 text-right">Acciones</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-100/50 text-sm relative">
              {citas.map((cita) => {
                const dateObj = new Date(cita.fecha_hora);
                const isCompleted = cita.estado === 'Completada';
                const isCancelled = cita.estado === 'Cancelada';
                const mascotaInfo = getMascotaInfo(cita.mascota_id);
                
                return (
                  <tr key={cita.id} className={`table-row-3d ${isCompleted ? 'bg-green-50/30' : isCancelled ? 'bg-red-50/30' : ''}`}>
                    <td className="p-4">
                      <div className="font-bold text-gray-800 flex items-center">
                        <Clock className="w-4 h-4 mr-2 text-clinical-blue/70" />
                        {dateObj.toLocaleDateString()} {dateObj.toLocaleTimeString([], {hour: '2-digit', minute:'2-digit'})}
                      </div>
                    </td>
                    <td className="p-4">
                      <p className="font-bold text-gray-800 flex items-center"><PawPrint className="w-3 h-3 mr-1 text-clinical-blue/70" /> {mascotaInfo.nombre} <span className="text-xs text-gray-500 font-normal ml-1">({mascotaInfo.especie})</span></p>
                      <p className="text-xs text-gray-500 flex items-center mt-0.5"><User className="w-3 h-3 mr-1 text-gray-400" /> Dueño: {mascotaInfo.propietario_nombre}</p>
                    </td>
                    <td className="p-4 text-gray-600 font-medium">{cita.motivo}</td>
                    <td className="p-4">
                      <span className={`px-3 py-1 rounded-full text-xs font-bold shadow-sm ${
                        isCompleted ? 'bg-green-100 text-green-800' : 
                        isCancelled ? 'bg-red-100 text-red-800' : 
                        'bg-yellow-100 text-yellow-800'
                      }`}>
                        {cita.estado}
                      </span>
                    </td>
                    <td className="p-4 text-right space-x-2">
                      {!isCompleted && !isCancelled && (
                        <>
                          <button onClick={() => updateEstado(cita.id, 'Completada')} className="text-green-500 hover:text-green-700 bg-green-50 hover:bg-green-100 p-1.5 rounded-full shadow-inner" title="Marcar como Completada">
                            <CheckCircle className="w-5 h-5" />
                          </button>
                          <button onClick={() => updateEstado(cita.id, 'Cancelada')} className="text-red-500 hover:text-red-700 bg-red-50 hover:bg-red-100 p-1.5 rounded-full shadow-inner ml-2" title="Cancelar Cita">
                            <XCircle className="w-5 h-5" />
                          </button>
                        </>
                      )}
                      <RoleGate allowedRoles={['Administrador', 'Veterinario']}>
                        <button onClick={() => handleDeleteCita(cita.id)} className="text-gray-400 hover:text-red-600 p-1.5 rounded ml-2 transition-all" title="Eliminar Cita">
                          <Trash2 className="w-5 h-5" />
                        </button>
                      </RoleGate>
                    </td>
                  </tr>
                )
              })}
            </tbody>
          </table>
        </div>
      )}
    </div>
  )
}
