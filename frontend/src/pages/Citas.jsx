import { useState, useEffect } from 'react'
import { useToast } from '../components/ui/ToastProvider'
import { TableSkeleton } from '../components/ui/Skeleton'
import api from '../api/axiosConfig'
import { Calendar as CalendarIcon, Clock, CheckCircle, XCircle, AlertCircle, Trash2, User, PawPrint, Plus, Save, Settings2, Stethoscope, CalendarClock } from 'lucide-react'
import { RoleGate } from '../components/RoleGate'
import PageHeader from '../components/ui/PageHeader'
import DataTable from '../components/ui/DataTable'
import Button from '../components/ui/Button'
import Modal from '../components/ui/Modal'
import Input from '../components/ui/Input'
import Card from '../components/ui/Card'
import StatusBadge from '../components/ui/StatusBadge'

const DIAS_SEMANA = [
  { key: 1, label: 'L' },
  { key: 2, label: 'M' },
  { key: 3, label: 'M' },
  { key: 4, label: 'J' },
  { key: 5, label: 'V' },
  { key: 6, label: 'S' },
  { key: 7, label: 'D' },
]

export default function Citas() {
  const toast = useToast();
  const [citas, setCitas] = useState([])
  const [clientes, setClientes] = useState([])
  const [loading, setLoading] = useState(true)
  const [horarios, setHorarios] = useState(null)
  const [showHorarios, setShowHorarios] = useState(false)
  const [savingHorarios, setSavingHorarios] = useState(false)
  const [savedHorarios, setSavedHorarios] = useState(false)
    
  const [showForm, setShowForm] = useState(false)
  const [newCita, setNewCita] = useState({ mascota_id: '', fecha_hora: '', motivo: '' })

  const [showAtenderForm, setShowAtenderForm] = useState(false)
  const [atenderCita, setAtenderCita] = useState(null)
  const [atenderData, setAtenderData] = useState({ diagnostico: '', tratamiento: '', peso: '' })

  const [showReprogramarForm, setShowReprogramarForm] = useState(false)
  const [reprogramarCita, setReprogramarCita] = useState(null)
  const [reprogramarFecha, setReprogramarFecha] = useState('')

  const [showCancelarForm, setShowCancelarForm] = useState(false)
  const [cancelarCita, setCancelarCita] = useState(null)
  const [motivoCancelacion, setMotivoCancelacion] = useState('')

  const toLocalInput = (iso) => {
    const d = new Date(iso)
    const pad = (n) => String(n).padStart(2, '0')
    return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}T${pad(d.getHours())}:${pad(d.getMinutes())}`
  }

  const openReprogramar = (cita) => {
    setReprogramarCita(cita)
    setReprogramarFecha(toLocalInput(cita.fecha_hora))
    setShowReprogramarForm(true)
  }

  const handleReprogramar = async (e) => {
    e.preventDefault()
    if (!reprogramarFecha) {
      toast.error("Selecciona una nueva fecha y hora.")
      setTimeout(() => toast.error(null), 3000)
      return
    }
    try {
      await api.put(`/api/citas/${reprogramarCita.id}/reprogramar`, { fecha_hora: new Date(reprogramarFecha).toISOString() })
      toast.success("Cita reprogramada correctamente.")
      setShowReprogramarForm(false)
      setReprogramarCita(null)
      fetchCitas()
      setTimeout(() => toast.success(null), 3000)
    } catch (err) {
      toast.error(err.response?.data?.detail || "Error al reprogramar la cita.")
      setTimeout(() => toast.error(null), 3000)
    }
  }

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

  const fetchHorarios = async () => {
    try {
      const res = await api.get('/api/configuracion/horarios')
      setHorarios(res.data)
    } catch (err) {
      console.error(err)
    }
  }

  const loadData = async () => {
    setLoading(true)
    await Promise.all([fetchCitas(), fetchClientes(), fetchHorarios()])
    setLoading(false)
  }

  useEffect(() => {
    loadData()
  }, [])

  const toggleDia = (key) => {
    setSavedHorarios(false)
    setHorarios((prev) => {
      const dias = prev.dias.includes(key) ? prev.dias.filter((d) => d !== key) : [...prev.dias, key]
      return { ...prev, dias: dias.sort((a, b) => a - b) }
    })
  }

  const saveHorarios = async () => {
    setSavingHorarios(true)
    try {
      const res = await api.put('/api/configuracion/horarios', horarios)
      setHorarios(res.data)
      setSavedHorarios(true)
      toast.success('Horarios de atención guardados correctamente')
    } catch (err) {
      setSavedHorarios(false)
      toast.error(err.response?.data?.detail || 'Error al guardar los horarios')
    } finally {
      setSavingHorarios(false)
    }
  }

  const formatResumenHorarios = () => {
    if (!horarios) return ''
    const nombreDias = { 1: 'Lunes', 2: 'Martes', 3: 'Miércoles', 4: 'Jueves', 5: 'Viernes', 6: 'Sábado', 7: 'Domingo' }
    const dias = horarios.dias.length === 0
      ? 'Sin días'
      : horarios.dias.map((d) => nombreDias[d]).join(', ')
    return `${dias} · ${horarios.hora_inicio} - ${horarios.hora_fin} · Turnos de ${horarios.duracion_min} min`
  }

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

  const openCancelar = (cita) => {
    setCancelarCita(cita)
    setMotivoCancelacion('')
    setShowCancelarForm(true)
  }

  const handleCancelar = async (e) => {
    e.preventDefault()
    if (!motivoCancelacion.trim()) {
      toast.error("Debes indicar el motivo de cancelación.")
      setTimeout(() => toast.error(null), 3000)
      return
    }
    try {
      await api.put(`/api/citas/${cancelarCita.id}/estado`, null, { params: { estado: 'Cancelada', motivo_cancelacion: motivoCancelacion.trim() } })
      toast.success("Cita cancelada correctamente.")
      setShowCancelarForm(false)
      setCancelarCita(null)
      fetchCitas()
      setTimeout(() => toast.success(null), 3000)
    } catch (err) {
      toast.error(err.response?.data?.detail || "Error al cancelar la cita.")
      setTimeout(() => toast.error(null), 3000)
    }
  }

  const openAtender = (cita) => {
    setAtenderCita(cita)
    setAtenderData({ diagnostico: '', tratamiento: '', peso: '' })
    setShowAtenderForm(true)
  }

  const handleAtenderCita = async (e) => {
    e.preventDefault()
    try {
      const payload = {
        diagnostico: atenderData.diagnostico,
        tratamiento: atenderData.tratamiento,
        peso: atenderData.peso ? Number(atenderData.peso) : null
      }
      await api.post(`/api/citas/${atenderCita.id}/atender`, payload)
      toast.success("Cita atendida y consulta registrada.")
      setShowAtenderForm(false)
      setAtenderCita(null)
      setAtenderData({ diagnostico: '', tratamiento: '', peso: '' })
      fetchCitas()
      setTimeout(() => toast.success(null), 3000)
    } catch (err) {
      toast.error(err.response?.data?.detail || "Error al atender la cita.")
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
            <Clock className="w-4 h-4 mr-2 text-indigo-600" />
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
            <p className="font-bold text-slate-900 flex items-center">
              <PawPrint className="w-3 h-3 mr-1 text-indigo-600" /> {mascotaInfo.nombre} 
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
                <RoleGate allowedRoles={['Administrador', 'Veterinario']}>
                  <button onClick={() => openAtender(item)} className="text-emerald-600 hover:text-emerald-600 bg-emerald-50 hover:bg-emerald-100 p-2 rounded-xl transition-colors" title="Atender cita y registrar consulta">
                    <Stethoscope className="w-4 h-4" />
                  </button>
                </RoleGate>
                <RoleGate allowedRoles={['Recepcionista']}>
                  <button onClick={() => updateEstado(item.id, 'Completada')} className="text-emerald-600 hover:text-emerald-600 bg-emerald-50 hover:bg-emerald-100 p-2 rounded-xl transition-colors" title="Marcar como Completada">
                    <CheckCircle className="w-4 h-4" />
                  </button>
                </RoleGate>
                <button onClick={() => openReprogramar(item)} className="text-indigo-600 hover:text-indigo-700 bg-indigo-50 hover:bg-indigo-100 p-2 rounded-xl transition-colors" title="Reprogramar Cita">
                  <CalendarClock className="w-4 h-4" />
                </button>
                <button onClick={() => openCancelar(item)} className="text-orange-500 hover:text-orange-400 bg-orange-500/10 hover:bg-orange-500/20 p-2 rounded-xl transition-colors" title="Cancelar Cita">
                  <XCircle className="w-4 h-4" />
                </button>
              </>
            )}
            <RoleGate allowedRoles={['Administrador', 'Veterinario']}>
              <button onClick={() => handleDeleteCita(item.id)} className="text-rose-600 hover:text-rose-600 bg-rose-50 hover:bg-rose-100 p-2 rounded-xl transition-colors" title="Eliminar Cita">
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
                className="w-full bg-white border border-slate-200 rounded-xl px-4 py-3 text-slate-900 focus:ring-1 focus:ring-indigo-500 outline-none transition-all"
              >
                <option value="" className="bg-white">Selecciona un paciente...</option>
                {allMascotas.map(m => (
                  <option key={m.id} value={m.id} className="bg-white">{m.nombre} (Dueño: {m.propietario_nombre})</option>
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

      {/* Modal Atender Cita */}
      <Modal isOpen={showAtenderForm} onClose={() => setShowAtenderForm(false)} title="Atender Cita" maxWidth="max-w-md">
        {atenderCita && (
          <div className="mb-4 p-4 rounded-xl bg-slate-50 border border-slate-200">
            <div className="flex items-center mb-2">
              <PawPrint className="w-4 h-4 mr-2 text-indigo-600" />
              <span className="font-bold text-slate-900">{getMascotaInfo(atenderCita.mascota_id).nombre}</span>
              <span className="text-xs text-slate-500 ml-2">({getMascotaInfo(atenderCita.mascota_id).especie})</span>
            </div>
            <p className="text-xs text-slate-400 flex items-center">
              <User className="w-3 h-3 mr-1" /> Dueño: {getMascotaInfo(atenderCita.mascota_id).propietario_nombre}
            </p>
            <p className="text-xs text-slate-400 mt-1">
              Motivo: {atenderCita.motivo} · {new Date(atenderCita.fecha_hora).toLocaleString()}
            </p>
          </div>
        )}
        <form onSubmit={handleAtenderCita} className="space-y-4">
          <Input label="Diagnóstico" required type="text" value={atenderData.diagnostico} onChange={e => setAtenderData({...atenderData, diagnostico: e.target.value})} />
          <Input label="Tratamiento" required type="text" value={atenderData.tratamiento} onChange={e => setAtenderData({...atenderData, tratamiento: e.target.value})} />
          <Input label="Peso (kg)" required type="number" step="0.1" min="0" value={atenderData.peso} onChange={e => setAtenderData({...atenderData, peso: e.target.value})} />
          <p className="text-xs text-slate-500">Al guardar, la cita quedará como Completada y la consulta se registrará en el historial clínico con su peso actual.</p>
          <div className="flex justify-end space-x-3 pt-4">
            <Button type="button" variant="ghost" onClick={() => setShowAtenderForm(false)}>Cancelar</Button>
            <Button type="submit" variant="primary">Guardar y Atender</Button>
          </div>
        </form>
      </Modal>

      {/* Modal Reprogramar Cita */}
      <Modal isOpen={showReprogramarForm} onClose={() => setShowReprogramarForm(false)} title="Reprogramar Cita" maxWidth="max-w-md">
        {reprogramarCita && (
          <div className="mb-4 p-4 rounded-xl bg-slate-50 border border-slate-200">
            <div className="flex items-center mb-2">
              <PawPrint className="w-4 h-4 mr-2 text-indigo-600" />
              <span className="font-bold text-slate-900">{getMascotaInfo(reprogramarCita.mascota_id).nombre}</span>
              <span className="text-xs text-slate-500 ml-2">({getMascotaInfo(reprogramarCita.mascota_id).especie})</span>
            </div>
            <p className="text-xs text-slate-400 flex items-center">
              <User className="w-3 h-3 mr-1" /> Dueño: {getMascotaInfo(reprogramarCita.mascota_id).propietario_nombre}
            </p>
            <p className="text-xs text-slate-400 mt-1">Motivo: {reprogramarCita.motivo}</p>
            <p className="text-xs text-slate-400 mt-0.5">Actual: {new Date(reprogramarCita.fecha_hora).toLocaleString()}</p>
          </div>
        )}
        <form onSubmit={handleReprogramar} className="space-y-4">
          <Input
            label="Nueva fecha y hora"
            type="datetime-local"
            required
            value={reprogramarFecha}
            onChange={(e) => setReprogramarFecha(e.target.value)}
          />
          <p className="text-xs text-slate-500">El sistema validará que el nuevo horario no esté ocupado por otra cita.</p>
          <div className="flex justify-end space-x-3 pt-4">
            <Button type="button" variant="ghost" onClick={() => setShowReprogramarForm(false)}>Cancelar</Button>
            <Button type="submit" variant="primary">Confirmar Reprogramación</Button>
          </div>
        </form>
      </Modal>

      <Modal isOpen={showCancelarForm} onClose={() => setShowCancelarForm(false)} title="Cancelar Cita">
        {cancelarCita && (
          <div className="mb-4 p-4 rounded-xl bg-slate-50 border border-slate-200">
            <div className="flex items-center mb-2">
              <PawPrint className="w-4 h-4 mr-2 text-orange-500" />
              <span className="font-bold text-slate-900">{getMascotaInfo(cancelarCita.mascota_id).nombre}</span>
              <span className="text-xs text-slate-500 ml-2">({getMascotaInfo(cancelarCita.mascota_id).especie})</span>
            </div>
            <p className="text-xs text-slate-400 flex items-center">
              <User className="w-3 h-3 mr-1" /> Dueño: {getMascotaInfo(cancelarCita.mascota_id).propietario_nombre}
            </p>
            <p className="text-xs text-slate-400 mt-1">Motivo: {cancelarCita.motivo}</p>
            <p className="text-xs text-slate-400 mt-0.5">Fecha: {new Date(cancelarCita.fecha_hora).toLocaleString()}</p>
          </div>
        )}
        <form onSubmit={handleCancelar} className="space-y-4">
          <Input
            label="Motivo de cancelación *"
            required
            value={motivoCancelacion}
            onChange={(e) => setMotivoCancelacion(e.target.value)}
            placeholder="Ej: El dueño no podrá asistir, emergencia, etc."
          />
          <div className="flex justify-end space-x-3 pt-4">
            <Button type="button" variant="ghost" onClick={() => setShowCancelarForm(false)}>Volver</Button>
            <Button type="submit" variant="danger">Confirmar Cancelación</Button>
          </div>
        </form>
      </Modal>

      {loading ? (
        <TableSkeleton />
      ) : (
        <>
        <Card className="p-5 bg-slate-50 backdrop-blur-lg border border-slate-200">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div className="flex items-center gap-3">
              <div className="p-2 rounded-xl bg-indigo-50 border border-indigo-100">
                <Clock className="w-5 h-5 text-indigo-600" />
              </div>
              <div>
                <h3 className="font-bold text-slate-900 flex items-center">
                  <Settings2 className="w-4 h-4 mr-2 text-indigo-600" /> Horarios de Atención
                </h3>
                <p className="text-xs text-slate-400 mt-0.5">{formatResumenHorarios()}</p>
              </div>
            </div>
            <RoleGate allowedRoles={['Administrador', 'Veterinario']}>
              <Button type="button" size="sm" variant="secondary" onClick={() => setShowHorarios(!showHorarios)}>
                {showHorarios ? 'Ocultar' : 'Configurar'}
              </Button>
            </RoleGate>
          </div>

          {showHorarios && horarios && (
            <div className="mt-5 pt-5 border-t border-slate-200 grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-5">
              <div>
                <label className="block text-xs font-bold text-slate-400 uppercase tracking-widest mb-2">Días de atención</label>
                <div className="flex gap-1.5 flex-wrap">
                  {DIAS_SEMANA.map((d) => (
                    <button
                      key={d.key}
                      type="button"
                      onClick={() => toggleDia(d.key)}
                      className={`w-9 h-9 rounded-xl text-sm font-bold border transition-colors
                        ${horarios.dias.includes(d.key)
                          ? 'bg-indigo-600 border-indigo-500 text-white'
                          : 'bg-slate-50 border-slate-200 text-slate-400 hover:bg-slate-100'}`}
                    >
                      {d.label}
                    </button>
                  ))}
                </div>
              </div>

              <Input
                label="Hora de apertura"
                type="time"
                value={horarios.hora_inicio}
                onChange={(e) => { setSavedHorarios(false); setHorarios({ ...horarios, hora_inicio: e.target.value }) }}
              />

              <Input
                label="Hora de cierre"
                type="time"
                value={horarios.hora_fin}
                onChange={(e) => { setSavedHorarios(false); setHorarios({ ...horarios, hora_fin: e.target.value }) }}
              />

              <div>
                <label className="block text-xs font-bold text-slate-400 uppercase tracking-widest mb-2">Duración del turno</label>
                <select
                  value={horarios.duracion_min}
                  onChange={(e) => { setSavedHorarios(false); setHorarios({ ...horarios, duracion_min: Number(e.target.value) }) }}
                  className="w-full bg-white border border-slate-200 rounded-xl px-4 py-3 text-slate-900 focus:ring-1 focus:ring-indigo-500 outline-none transition-all"
                >
                  <option value={15} className="bg-white">15 minutos</option>
                  <option value={30} className="bg-white">30 minutos</option>
                  <option value={60} className="bg-white">1 hora</option>
                </select>
              </div>

              <div className="md:col-span-2 lg:col-span-4 flex justify-end">
                <Button type="button" variant={savedHorarios ? 'success' : 'primary'} onClick={saveHorarios} isLoading={savingHorarios}>
                  {savedHorarios ? (
                    <>
                      <CheckCircle className="w-4 h-4 mr-2" /> Guardado
                    </>
                  ) : (
                    <>
                      <Save className="w-4 h-4 mr-2" /> Guardar Horarios
                    </>
                  )}
                </Button>
              </div>
            </div>
          )}
        </Card>

        <DataTable 
          columns={columns}
          data={citas}
          emptyMessage="No hay citas programadas"
        />
        </>
      )}
    </div>
  )
}
