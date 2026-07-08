import { useState, useEffect } from 'react'
import { useToast } from '../components/ui/ToastProvider'
import { TableSkeleton } from '../components/ui/Skeleton'
import api from '../api/axiosConfig'
import { Search, PawPrint, Calendar, User, Printer, Plus, Activity } from 'lucide-react'
import { RoleGate } from '../components/RoleGate'
import PageHeader from '../components/ui/PageHeader'
import DataTable from '../components/ui/DataTable'
import Button from '../components/ui/Button'
import Modal from '../components/ui/Modal'
import Input from '../components/ui/Input'
import StatusBadge from '../components/ui/StatusBadge'
import jsPDF from 'jspdf'
import 'jspdf-autotable'

export default function Historial() {
  const toast = useToast();
  const [clientes, setClientes] = useState([])
  const [citas, setCitas] = useState([])
  const [loading, setLoading] = useState(true)
  
  const [searchTerm, setSearchTerm] = useState('')
  const [selectedMascotaId, setSelectedMascotaId] = useState(null)
  
  const [showVacunaForm, setShowVacunaForm] = useState(false)
  const [newVacuna, setNewVacuna] = useState({ tipo: '', fecha_aplicacion: new Date().toISOString().split('T')[0], proxima_dosis: '' })
    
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
      toast.success("Vacuna registrada exitosamente.")
      setShowVacunaForm(false)
      setNewVacuna({ tipo: '', fecha_aplicacion: new Date().toISOString().split('T')[0], proxima_dosis: '' })
      loadData()
      setTimeout(() => toast.success(null), 3000)
    } catch (err) {
      toast.error("Error al registrar vacuna.")
      setTimeout(() => toast.error(null), 3000)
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
      startY: 70,
      theme: 'grid',
      headStyles: { fillColor: [34, 211, 238] }
    })

    if (selectedMascota.vacunas && selectedMascota.vacunas.length > 0) {
      const finalY = doc.lastAutoTable.finalY || 70
      doc.setFontSize(12)
      doc.text("Registro de Vacunación", 14, finalY + 15)
      
      const vacColumn = ["Vacuna", "Fecha Aplicación", "Próxima Dosis"]
      const vacRows = selectedMascota.vacunas.map(v => [
        v.tipo, 
        new Date(v.fecha_aplicacion).toLocaleDateString(), 
        v.proxima_dosis ? new Date(v.proxima_dosis).toLocaleDateString() : 'N/A'
      ])

      doc.autoTable({
        head: [vacColumn],
        body: vacRows,
        startY: finalY + 20,
        theme: 'grid',
        headStyles: { fillColor: [16, 185, 129] } // Emerald green for vaccines
      })
    }

    doc.save(`Expediente_${selectedMascota.nombre.replace(/\s+/g, '_')}.pdf`)
  }

  const columnsCitas = [
    {
      header: 'Fecha y Hora',
      accessor: 'fecha_hora',
      render: (item) => {
        const d = new Date(item.fecha_hora)
        return <span className="font-bold text-white">{d.toLocaleDateString()} {d.toLocaleTimeString([], {hour: '2-digit', minute:'2-digit'})}</span>
      }
    },
    { header: 'Motivo', accessor: 'motivo', render: (item) => <span className="text-slate-300">{item.motivo}</span> },
    { header: 'Estado', accessor: 'estado', render: (item) => <StatusBadge status={item.estado} /> }
  ]

  const columnsVacunas = [
    { header: 'Vacuna', accessor: 'tipo', render: (item) => <span className="font-bold text-white">{item.tipo}</span> },
    { header: 'Fecha Aplicación', accessor: 'fecha_aplicacion', render: (item) => <span className="text-slate-300">{new Date(item.fecha_aplicacion).toLocaleDateString()}</span> },
    { header: 'Próxima Dosis', accessor: 'proxima_dosis', render: (item) => <span className="text-cyan-400 font-bold">{item.proxima_dosis ? new Date(item.proxima_dosis).toLocaleDateString() : 'No requerida'}</span> }
  ]

  return (
    <div className="space-y-6 animate-fade-in-up">
      <PageHeader 
        title="Historial Clínico" 
        description="Expedientes de pacientes y registro de vacunación"
      />

            
      <div className="grid grid-cols-1 lg:grid-cols-4 gap-6">
        
        {/* Panel lateral: Buscador de Pacientes */}
        <div className="lg:col-span-1 flex flex-col h-[70vh]">
          <div className="relative mb-4">
            <Search className="absolute left-3 top-2.5 h-5 w-5 text-slate-400" />
            <input 
              type="text"
              placeholder="Buscar paciente o dueño..."
              value={searchTerm}
              onChange={(e) => setSearchTerm(e.target.value)}
              className="w-full pl-10 pr-4 py-2 bg-black/50 border border-white/10 rounded-xl text-white focus:ring-1 focus:ring-cyan-500 outline-none"
            />
          </div>
          
          <div className="flex-1 overflow-y-auto space-y-2 pr-2">
            {filteredMascotas.map(m => (
              <div 
                key={m.id} 
                onClick={() => setSelectedMascotaId(m.id)}
                className={`p-4 rounded-xl cursor-pointer border transition-all ${selectedMascotaId === m.id ? 'bg-cyan-500/10 border-cyan-500/50 shadow-[0_0_15px_rgba(34,211,238,0.2)]' : 'bg-[#0f0a1c]/80 border-white/5 hover:border-cyan-500/30'}`}
              >
                <div className="flex items-center">
                  <div className={`p-2 rounded-lg mr-3 ${selectedMascotaId === m.id ? 'bg-cyan-500/20 text-cyan-400' : 'bg-white/5 text-slate-400'}`}>
                    <PawPrint className="w-5 h-5" />
                  </div>
                  <div>
                    <h4 className={`font-bold ${selectedMascotaId === m.id ? 'text-cyan-400' : 'text-white'}`}>{m.nombre}</h4>
                    <p className="text-xs text-slate-500">{m.especie}</p>
                  </div>
                </div>
              </div>
            ))}
            {filteredMascotas.length === 0 && (
              <p className="text-slate-500 text-sm text-center mt-4">No se encontraron resultados.</p>
            )}
          </div>
        </div>

        {/* Panel principal: Expediente */}
        <div className="lg:col-span-3">
          {!selectedMascotaId ? (
            <div className="h-full min-h-[400px] flex flex-col items-center justify-center bg-[#0f0a1c]/50 border border-white/5 rounded-2xl">
              <PawPrint className="w-16 h-16 text-slate-600 mb-4 opacity-50" />
              <p className="text-slate-400 text-lg">Selecciona un paciente para ver su historial</p>
            </div>
          ) : (
            <div className="space-y-6">
              
              {/* Tarjeta de Información del Paciente */}
              <div className="bg-[#0f0a1c]/80 border border-white/5 rounded-2xl p-6 shadow-xl relative overflow-hidden">
                <div className="absolute top-0 right-0 w-64 h-64 bg-cyan-500/10 rounded-full blur-[80px] -translate-y-1/2 translate-x-1/4 pointer-events-none"></div>
                
                <div className="flex justify-between items-start relative z-10">
                  <div className="flex items-center">
                    <div className="w-20 h-20 rounded-2xl bg-cyan-500/10 border border-cyan-500/20 flex items-center justify-center mr-6 shadow-inner">
                      <PawPrint className="w-10 h-10 text-cyan-400" />
                    </div>
                    <div>
                      <h2 className="text-3xl font-extrabold text-white tracking-tight flex items-center">
                        {selectedMascota.nombre}
                      </h2>
                      <div className="flex space-x-4 mt-2 text-sm">
                        <p className="text-cyan-400 font-bold bg-cyan-500/10 px-2 py-1 rounded-md">{selectedMascota.especie} {selectedMascota.raza && `- ${selectedMascota.raza}`}</p>
                        <p className="text-slate-400 flex items-center"><User className="w-4 h-4 mr-1"/> Propietario: {selectedMascota.propietario_nombre}</p>
                      </div>
                    </div>
                  </div>
                  <Button onClick={exportPDF} variant="secondary">
                    <Printer className="w-4 h-4 mr-2" /> PDF
                  </Button>
                </div>
              </div>

              {/* Registro de Vacunas */}
              <div className="bg-[#0f0a1c]/80 border border-white/5 rounded-2xl p-6 shadow-xl">
                <div className="flex justify-between items-center mb-6">
                  <h3 className="text-lg font-bold text-white flex items-center">
                    <Activity className="w-5 h-5 mr-2 text-green-400" /> Carnet de Vacunación
                  </h3>
                  <RoleGate allowedRoles={['Administrador', 'Veterinario']}>
                    <Button onClick={() => setShowVacunaForm(true)} variant="primary" className="bg-green-500 hover:bg-green-400 text-black">
                      <Plus className="w-4 h-4 mr-1" /> Registrar Vacuna
                    </Button>
                  </RoleGate>
                </div>
                
                {(!selectedMascota.vacunas || selectedMascota.vacunas.length === 0) ? (
                  <p className="text-slate-500 italic text-sm">No hay vacunas registradas para este paciente.</p>
                ) : (
                  <DataTable columns={columnsVacunas} data={selectedMascota.vacunas} emptyMessage="" />
                )}
              </div>

              {/* Historial de Citas */}
              <div className="bg-[#0f0a1c]/80 border border-white/5 rounded-2xl p-6 shadow-xl">
                <h3 className="text-lg font-bold text-white flex items-center mb-6">
                  <Calendar className="w-5 h-5 mr-2 text-cyan-400" /> Historial de Visitas Clínicas
                </h3>
                
                <DataTable 
                  columns={columnsCitas} 
                  data={historialCitas} 
                  emptyMessage="No hay historial de visitas para este paciente." 
                />
              </div>

            </div>
          )}
        </div>
      </div>

      {/* Modal Nueva Vacuna */}
      <Modal isOpen={showVacunaForm} onClose={() => setShowVacunaForm(false)} title={`Registrar Vacuna para ${selectedMascota?.nombre}`} maxWidth="max-w-md">
        <form onSubmit={handleCreateVacuna} className="space-y-4">
          <Input label="Tipo de Vacuna / Desparasitante" required type="text" value={newVacuna.tipo} onChange={e => setNewVacuna({...newVacuna, tipo: e.target.value})} />
          <Input label="Fecha de Aplicación" required type="date" value={newVacuna.fecha_aplicacion} onChange={e => setNewVacuna({...newVacuna, fecha_aplicacion: e.target.value})} />
          <Input label="Próxima Dosis (Opcional)" type="date" value={newVacuna.proxima_dosis} onChange={e => setNewVacuna({...newVacuna, proxima_dosis: e.target.value})} />
          <div className="flex justify-end space-x-3 pt-4">
            <Button type="button" variant="ghost" onClick={() => setShowVacunaForm(false)}>Cancelar</Button>
            <Button type="submit" variant="primary">Guardar Registro</Button>
          </div>
        </form>
      </Modal>

    </div>
  )
}
