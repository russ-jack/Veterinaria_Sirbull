import { useState, useEffect } from 'react'
import api from '../api/axiosConfig'
import { Activity, Search, PawPrint, Calendar, User, Printer, Plus } from 'lucide-react'
import { RoleGate } from '../components/RoleGate'
import jsPDF from 'jspdf'
import 'jspdf-autotable'

export default function Historial() {
  const [clientes, setClientes] = useState([])
  const [citas, setCitas] = useState([])
  const [loading, setLoading] = useState(true)
  
  const [searchTerm, setSearchTerm] = useState('')
  const [selectedMascotaId, setSelectedMascotaId] = useState(null)
  
  const [showVacunaForm, setShowVacunaForm] = useState(false)
  const [newVacuna, setNewVacuna] = useState({ tipo: '', fecha_aplicacion: new Date().toISOString().split('T')[0], proxima_dosis: '' })
  const [error, setError] = useState(null)
  const [success, setSuccess] = useState(null)

  const loadData = async () => {
    try {
      setLoading(true)
      const [clientesRes, citasRes] = await Promise.all([
        api.get('/api/clientes'),
        api.get('/api/citas')
      ])
      setClientes(clientesRes.data)
      setCitas(citasRes.data)
    } catch (err) {
      console.error(err)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    loadData()
  }, [])

  const allMascotas = clientes.flatMap(c => 
    c.mascotas.map(m => ({ ...m, propietario_nombre: c.nombre, dni: c.dni, telefono: c.telefono }))
  )

  const filteredMascotas = allMascotas.filter(m => 
    m.nombre.toLowerCase().includes(searchTerm.toLowerCase()) || 
    m.propietario_nombre.toLowerCase().includes(searchTerm.toLowerCase()) ||
    m.dni.includes(searchTerm)
  )

  const selectedMascota = allMascotas.find(m => m.id === selectedMascotaId)
  
  const historialCitas = citas
    .filter(c => c.mascota_id === selectedMascotaId)
    .sort((a, b) => new Date(b.fecha_hora) - new Date(a.fecha_hora))

  const handleCreateVacuna = async (e) => {
    e.preventDefault()
    try {
      const payload = {
        tipo: newVacuna.tipo,
        fecha_aplicacion: newVacuna.fecha_aplicacion,
        proxima_dosis: newVacuna.proxima_dosis ? newVacuna.proxima_dosis : null
      }
      await api.post(`/api/mascotas/${selectedMascotaId}/vacunas`, payload)
      setSuccess("Vacuna registrada exitosamente.")
      setShowVacunaForm(false)
      setNewVacuna({ tipo: '', fecha_aplicacion: new Date().toISOString().split('T')[0], proxima_dosis: '' })
      setTimeout(() => setSuccess(null), 3000)
    } catch (err) {
      setError("Error al registrar vacuna.")
      setTimeout(() => setError(null), 3000)
    }
  }

  const exportPDF = () => {
    if (!selectedMascota) return;

    const doc = new jsPDF()
    doc.setFontSize(18)
    doc.text("Clínica Veterinaria Sirbull", 14, 20)
    
    doc.setFontSize(14)
    doc.text("Expediente Clínico", 14, 30)
    
    doc.setFontSize(10)
    doc.text(`Paciente: ${selectedMascota.nombre} (${selectedMascota.especie} - ${selectedMascota.raza || 'Mestizo'})`, 14, 40)
    doc.text(`Propietario: ${selectedMascota.propietario_nombre}`, 14, 45)
    doc.text(`DNI: ${selectedMascota.dni} | Tel: ${selectedMascota.telefono}`, 14, 50)
    
    doc.text(`Fecha de emisión: ${new Date().toLocaleDateString()}`, 14, 60)

    const tableColumn = ["Fecha y Hora", "Motivo de Visita", "Estado"]
    const tableRows = []

    historialCitas.forEach(cita => {
      const d = new Date(cita.fecha_hora)
      const rowData = [
        `${d.toLocaleDateString()} ${d.toLocaleTimeString([], {hour: '2-digit', minute:'2-digit'})}`,
        cita.motivo,
        cita.estado
      ]
      tableRows.push(rowData)
    })

    doc.autoTable({
      head: [tableColumn],
      body: tableRows,
      startY: 65,
      theme: 'grid',
      headStyles: { fillColor: [37, 99, 235] }
    })

    doc.save(`Expediente_${selectedMascota.nombre}_${Date.now()}.pdf`)
  }

  return (
    <div className="space-y-6 relative z-10">
      <div className="flex justify-between items-center">
        <div>
          <h2 className="text-3xl font-bold text-gray-800 flex items-center">
            <Activity className="w-8 h-8 mr-3 text-clinical-blue drop-shadow-sm" />
            Historial Clínico
          </h2>
          <p className="text-gray-500 mt-1">Expediente completo de los pacientes</p>
        </div>
      </div>

      {error && <div className="bg-red-50 text-red-600 p-4 rounded-xl shadow-sm border border-red-100 font-bold">{error}</div>}
      {success && <div className="bg-green-50 text-green-700 p-4 rounded-xl shadow-sm border border-green-100 font-bold">{success}</div>}

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-1 glass-panel p-4 flex flex-col h-[70vh]">
          <div className="relative mb-4">
            <Search className="absolute left-3 top-2.5 h-5 w-5 text-gray-400" />
            <input 
              type="text"
              placeholder="Buscar paciente o dueño..."
              value={searchTerm}
              onChange={(e) => setSearchTerm(e.target.value)}
              className="w-full pl-10 pr-4 py-2 input-3d"
            />
          </div>
          
          <div className="flex-1 overflow-y-auto space-y-2 pr-2">
            {loading ? (
              <div className="text-center py-4 text-gray-500">Cargando pacientes...</div>
            ) : filteredMascotas.map(mascota => (
              <button 
                key={mascota.id}
                onClick={() => { setSelectedMascotaId(mascota.id); setShowVacunaForm(false); }}
                className={`w-full text-left p-3 rounded-xl border transition-all duration-200 flex items-center ${
                  selectedMascotaId === mascota.id 
                    ? 'bg-gradient-to-r from-blue-50 to-white border-clinical-blue shadow-md scale-[1.02]' 
                    : 'bg-white/50 border-white/40 hover:bg-white/80 hover:shadow-sm'
                }`}
              >
                <div className={`p-2 rounded-full mr-3 shadow-inner ${selectedMascotaId === mascota.id ? 'bg-clinical-blue text-white' : 'bg-gray-100 text-gray-500'}`}>
                  <PawPrint className="w-5 h-5" />
                </div>
                <div>
                  <p className={`font-bold ${selectedMascotaId === mascota.id ? 'text-blue-900' : 'text-gray-800'}`}>
                    {mascota.nombre}
                  </p>
                  <p className="text-xs text-gray-500 flex items-center">
                    <User className="w-3 h-3 mr-1" /> {mascota.propietario_nombre}
                  </p>
                </div>
              </button>
            ))}
          </div>
        </div>

        <div className="lg:col-span-2 glass-panel p-6 overflow-y-auto h-[70vh]">
          {selectedMascota ? (
            <div>
              <div className="border-b border-gray-200/50 pb-4 mb-6 flex justify-between items-start">
                <div>
                  <h3 className="text-2xl font-bold text-gray-800 flex items-center drop-shadow-sm">
                    <PawPrint className="w-6 h-6 mr-2 text-clinical-blue" />
                    Expediente: {selectedMascota.nombre}
                  </h3>
                  <p className="text-gray-500 mt-1 capitalize font-medium">{selectedMascota.especie} {selectedMascota.raza ? `- ${selectedMascota.raza}` : ''}</p>
                </div>
                <div className="text-right flex flex-col items-end space-y-2">
                  <div className="bg-white/50 px-4 py-2 rounded-xl shadow-sm border border-white/50 mb-2">
                    <p className="font-bold text-gray-700">Dueño: {selectedMascota.propietario_nombre}</p>
                    <p className="text-gray-500 text-sm">DNI: {selectedMascota.dni}</p>
                  </div>
                  <div className="flex space-x-2">
                    <RoleGate allowedRoles={['Administrador', 'Veterinario']}>
                      <button onClick={() => setShowVacunaForm(!showVacunaForm)} className="btn-3d flex items-center bg-gradient-to-b from-gray-700 to-gray-800 hover:shadow-lg shadow-gray-900/20">
                        <Plus className="w-4 h-4 mr-1" /> Vacuna
                      </button>
                    </RoleGate>
                    <button onClick={exportPDF} className="btn-3d flex items-center">
                      <Printer className="w-4 h-4 mr-1" /> Exportar PDF
                    </button>
                  </div>
                </div>
              </div>

              {showVacunaForm && (
                <RoleGate allowedRoles={['Administrador', 'Veterinario']}>
                  <div className="glass-panel border-blue-200/50 p-4 mb-6 relative overflow-hidden">
                    <div className="absolute inset-0 bg-blue-50/40 -z-10"></div>
                    <h4 className="font-bold text-blue-900 mb-3 drop-shadow-sm">Registrar Aplicación de Vacuna</h4>
                    <form onSubmit={handleCreateVacuna} className="grid grid-cols-1 md:grid-cols-3 gap-4">
                      <div>
                        <label className="text-xs text-gray-600 mb-1 block">Tipo de Vacuna</label>
                        <input type="text" required placeholder="Ej. Antirrábica" value={newVacuna.tipo} onChange={e => setNewVacuna({...newVacuna, tipo: e.target.value})} className="w-full input-3d" />
                      </div>
                      <div>
                        <label className="text-xs text-gray-600 mb-1 block">Fecha Aplicación</label>
                        <input type="date" required value={newVacuna.fecha_aplicacion} onChange={e => setNewVacuna({...newVacuna, fecha_aplicacion: e.target.value})} className="w-full input-3d" />
                      </div>
                      <div>
                        <label className="text-xs text-gray-600 mb-1 block">Próxima Dosis (Opcional)</label>
                        <input type="date" value={newVacuna.proxima_dosis} onChange={e => setNewVacuna({...newVacuna, proxima_dosis: e.target.value})} className="w-full input-3d" />
                      </div>
                      <div className="md:col-span-3 flex justify-end space-x-2 mt-2">
                        <button type="button" onClick={() => setShowVacunaForm(false)} className="px-3 py-1.5 text-gray-500 font-medium hover:text-gray-700">Cancelar</button>
                        <button type="submit" className="btn-3d">Guardar Registro</button>
                      </div>
                    </form>
                  </div>
                </RoleGate>
              )}

              <h4 className="font-bold text-gray-700 mb-4 flex items-center drop-shadow-sm">
                <Calendar className="w-5 h-5 mr-2 text-gray-400" />
                Historial de Visitas
              </h4>

              {historialCitas.length === 0 ? (
                <div className="bg-white/40 p-6 rounded-xl text-center text-gray-500 border border-white">
                  El paciente no tiene registro de citas ni visitas previas.
                </div>
              ) : (
                <div className="space-y-4 relative before:absolute before:inset-0 before:ml-5 before:-translate-x-px md:before:mx-auto md:before:translate-x-0 before:h-full before:w-1 before:bg-gradient-to-b before:from-transparent before:via-blue-200 before:to-transparent">
                  {historialCitas.map(cita => {
                    const dateObj = new Date(cita.fecha_hora);
                    return (
                      <div key={cita.id} className="relative flex items-center justify-between md:justify-normal md:odd:flex-row-reverse group">
                        <div className={`flex items-center justify-center w-10 h-10 rounded-full border-4 border-white shrink-0 md:order-1 md:group-odd:-translate-x-1/2 md:group-even:translate-x-1/2 shadow-md z-10 ${
                          cita.estado === 'Completada' ? 'bg-gradient-to-br from-green-400 to-green-500' : 
                          cita.estado === 'Cancelada' ? 'bg-gradient-to-br from-red-400 to-red-500' : 'bg-gradient-to-br from-yellow-300 to-yellow-400'
                        }`}>
                        </div>
                        <div className="w-[calc(100%-4rem)] md:w-[calc(50%-2.5rem)] card-3d p-4">
                          <div className="flex items-center justify-between space-x-2 mb-2">
                            <div className="font-bold text-gray-800">{dateObj.toLocaleDateString()}</div>
                            <div className={`text-xs font-bold px-2 py-1 rounded-full shadow-sm ${
                              cita.estado === 'Completada' ? 'bg-green-100 text-green-700' : 
                              cita.estado === 'Cancelada' ? 'bg-red-100 text-red-700' : 'bg-yellow-100 text-yellow-700'
                            }`}>{cita.estado}</div>
                          </div>
                          <div className="text-sm text-gray-700 font-medium mb-1 leading-snug">{cita.motivo}</div>
                          <div className="text-xs text-gray-400 font-mono">{dateObj.toLocaleTimeString([], {hour: '2-digit', minute:'2-digit'})}</div>
                        </div>
                      </div>
                    )
                  })}
                </div>
              )}
            </div>
          ) : (
            <div className="h-full flex flex-col items-center justify-center text-gray-400 opacity-60">
              <Search className="w-16 h-16 mb-4 drop-shadow-md" />
              <p className="text-lg font-bold">Selecciona un paciente</p>
              <p className="text-sm mt-1">para visualizar su expediente clínico.</p>
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
