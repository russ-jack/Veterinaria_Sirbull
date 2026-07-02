import { useState, useEffect } from 'react'
import api from '../api/axiosConfig'
import { Plus, Users, User, PawPrint, AlertCircle, Trash2, UserPlus } from 'lucide-react'
import { RoleGate } from '../components/RoleGate'

export default function Clientes() {
  const [clientes, setClientes] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)

  const [newCliente, setNewCliente] = useState({ dni: '', nombre: '', telefono: '', email: '' })
  const [showMascotaForm, setShowMascotaForm] = useState(null) 
  const [newMascota, setNewMascota] = useState({ nombre: '', especie: '', raza: '' })

  const fetchClientes = async () => {
    try {
      setLoading(true)
      const res = await api.get('/api/clientes')
      setClientes(res.data)
    } catch (err) {
      setError('Error al cargar la lista de clientes.')
      console.error(err)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    fetchClientes()
  }, [])

  const handleCreateCliente = async (e) => {
    e.preventDefault()
    try {
      await api.post('/api/clientes', newCliente)
      setNewCliente({ dni: '', nombre: '', telefono: '', email: '' })
      fetchClientes()
    } catch (err) {
      setError(err.response?.data?.detail || "Error al crear cliente")
      setTimeout(() => setError(null), 3000)
    }
  }

  const handleCreateMascota = async (e, cliente_id) => {
    e.preventDefault()
    try {
      await api.post(`/api/clientes/${cliente_id}/mascotas`, newMascota)
      setNewMascota({ nombre: '', especie: '', raza: '' })
      setShowMascotaForm(null)
      fetchClientes()
    } catch (err) {
      setError("Error al registrar mascota")
      setTimeout(() => setError(null), 3000)
    }
  }

  const handleDeleteCliente = async (id) => {
    if(!window.confirm("¿Estás seguro de eliminar este cliente? Se borrarán sus mascotas y citas asociadas.")) return;
    try {
      await api.delete(`/api/clientes/${id}`)
      fetchClientes()
    } catch(err) {
      setError("Error al eliminar cliente.")
      setTimeout(() => setError(null), 3000)
    }
  }

  return (
    <div className="space-y-6 relative z-10">
      <div className="flex justify-between items-center">
        <div>
          <h2 className="text-3xl font-bold text-gray-800 flex items-center">
            <Users className="w-8 h-8 mr-3 text-clinical-blue drop-shadow-sm" />
            Directorio de Clientes
          </h2>
          <p className="text-gray-500 mt-1">Gestión de propietarios y sus mascotas asociadas</p>
        </div>
      </div>

      {error && (
        <div className="bg-red-50 text-red-600 p-4 rounded-xl flex items-center border border-red-100 shadow-sm">
          <AlertCircle className="w-5 h-5 mr-2" />
          {error}
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Formulario Nuevo Cliente */}
        <div className="glass-panel p-6 h-fit sticky top-6 z-20">
          <h3 className="text-lg font-bold text-gray-800 mb-4 flex items-center drop-shadow-sm">
            <UserPlus className="w-5 h-5 mr-2 text-clinical-blue" />
            Nuevo Cliente
          </h3>
          <form onSubmit={handleCreateCliente} className="space-y-4">
            <input type="text" placeholder="DNI / Documento" required value={newCliente.dni} onChange={e => setNewCliente({...newCliente, dni: e.target.value})} className="w-full input-3d" />
            <input type="text" placeholder="Nombre Completo" required value={newCliente.nombre} onChange={e => setNewCliente({...newCliente, nombre: e.target.value})} className="w-full input-3d" />
            <input type="text" placeholder="Teléfono" required value={newCliente.telefono} onChange={e => setNewCliente({...newCliente, telefono: e.target.value})} className="w-full input-3d" />
            <input type="email" placeholder="Correo Electrónico (Opcional)" value={newCliente.email} onChange={e => setNewCliente({...newCliente, email: e.target.value})} className="w-full input-3d" />
            <button type="submit" className="w-full btn-3d mt-4">
              Registrar Cliente
            </button>
          </form>
        </div>

        {/* Lista de Clientes */}
        <div className="lg:col-span-2 space-y-6">
          {loading ? (
            <div className="flex justify-center p-12"><div className="animate-spin rounded-full h-12 w-12 border-b-2 border-clinical-blue"></div></div>
          ) : clientes.length === 0 ? (
            <div className="glass-panel p-12 text-center text-gray-500">
              <Users className="w-12 h-12 mx-auto mb-3 text-gray-300 drop-shadow-sm" />
              <p className="text-lg font-medium">No hay clientes registrados en el sistema.</p>
              <p className="text-sm mt-1">Usa el formulario para empezar.</p>
            </div>
          ) : (
            clientes.map(cliente => (
              <div key={cliente.id} className="card-3d overflow-hidden flex flex-col">
                <div className="bg-white/40 p-4 border-b border-gray-100 flex justify-between items-center backdrop-blur-md">
                  <div className="flex items-center">
                    <User className="w-6 h-6 text-clinical-blue mr-3 drop-shadow-sm" />
                    <div>
                      <h3 className="font-bold text-gray-800 text-lg">{cliente.nombre}</h3>
                      <p className="text-sm text-gray-500 font-mono">DNI: {cliente.dni} | Tel: {cliente.telefono}</p>
                    </div>
                  </div>
                  <div className="flex space-x-2">
                    <button 
                      onClick={() => setShowMascotaForm(showMascotaForm === cliente.id ? null : cliente.id)}
                      className="text-sm btn-3d-secondary flex items-center"
                    >
                      <Plus className="w-4 h-4 mr-1" />
                      Mascota
                    </button>
                    <RoleGate allowedRoles={['Administrador']}>
                      <button 
                        onClick={() => handleDeleteCliente(cliente.id)}
                        className="text-sm btn-3d-danger flex items-center px-3"
                        title="Eliminar Cliente"
                      >
                        <Trash2 className="w-4 h-4" />
                      </button>
                    </RoleGate>
                  </div>
                </div>

                {/* Formulario Agregar Mascota */}
                {showMascotaForm === cliente.id && (
                  <div className="p-4 bg-blue-50/50 border-b border-blue-100 backdrop-blur-md">
                    <form onSubmit={(e) => handleCreateMascota(e, cliente.id)} className="flex items-center space-x-3">
                      <input type="text" placeholder="Nombre" required value={newMascota.nombre} onChange={e => setNewMascota({...newMascota, nombre: e.target.value})} className="input-3d w-1/3 py-1.5" />
                      <input type="text" placeholder="Especie" required value={newMascota.especie} onChange={e => setNewMascota({...newMascota, especie: e.target.value})} className="input-3d w-1/3 py-1.5" />
                      <input type="text" placeholder="Raza" value={newMascota.raza} onChange={e => setNewMascota({...newMascota, raza: e.target.value})} className="input-3d w-1/3 py-1.5" />
                      <button type="submit" className="btn-3d py-1.5 px-4 whitespace-nowrap">Añadir</button>
                    </form>
                  </div>
                )}

                {/* Lista de Mascotas */}
                <div className="p-4 bg-white/30 backdrop-blur-sm">
                  {cliente.mascotas && cliente.mascotas.length > 0 ? (
                    <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
                      {cliente.mascotas.map(mascota => (
                        <div key={mascota.id} className="bg-white/70 border border-white shadow-sm rounded-xl p-3 flex items-start hover:scale-105 transition-transform duration-200">
                          <div className="bg-gradient-to-br from-indigo-100 to-blue-100 text-indigo-500 p-2 rounded-full mr-3 shadow-inner">
                            <PawPrint className="w-5 h-5" />
                          </div>
                          <div>
                            <p className="font-bold text-gray-800">{mascota.nombre}</p>
                            <p className="text-xs text-gray-500 capitalize font-medium">{mascota.especie} {mascota.raza ? `- ${mascota.raza}` : ''}</p>
                          </div>
                        </div>
                      ))}
                    </div>
                  ) : (
                    <p className="text-sm text-gray-400 italic text-center py-2">No hay mascotas registradas para este cliente.</p>
                  )}
                </div>
              </div>
            ))
          )}
        </div>
      </div>
    </div>
  )
}
