import React, { useEffect, useState } from 'react';
import { useToast } from '../components/ui/ToastProvider';
import { TableSkeleton } from '../components/ui/Skeleton';
import { useAuthStore } from '../store/authStore';
import api from '../api/axiosConfig';
import { Activity, Clock, AlertTriangle, Fingerprint, Calendar, Camera } from 'lucide-react';
import Card from '../components/ui/Card';
import StatusBadge from '../components/ui/StatusBadge';
import PageHeader from '../components/ui/PageHeader';
import Button from '../components/ui/Button';
import Modal from '../components/ui/Modal';
import Input from '../components/ui/Input';

export default function PortalCliente() {
  const toast = useToast();
  const [mascotas, setMascotas] = useState([]);
  const [recordatorios, setRecordatorios] = useState([]);
  const [loading, setLoading] = useState(true);

  // States for Cita Modal
  const [showCitaModal, setShowCitaModal] = useState(false);
  const [selectedMascotaId, setSelectedMascotaId] = useState(null);
  
  const [newCita, setNewCita] = useState({ fecha_hora: '', motivo: '' });
  ;

  useEffect(() => {
    const fetchData = async () => {
      try {
        const [mascotasRes, recRes] = await Promise.all([
          api.get('/api/mascotas'),
          api.get('/api/recordatorios')
        ]);
        setMascotas(mascotasRes.data);
        setRecordatorios(recRes.data);
      } catch (err) {
        console.error("Error fetching data", err);
      } finally {
        setTimeout(() => setLoading(false), 800);
      }
    };
    fetchData();
  }, []);

  const handlePhotoUpload = async (mascotaId, file) => {
    if (!file) return;
    const reader = new FileReader();
    reader.onloadend = async () => {
      const base64String = reader.result;
      try {
        await api.put(`/api/mascotas/${mascotaId}/foto`, { foto_base64: base64String });
        setMascotas(prev => prev.map(m => m.id === mascotaId ? { ...m, foto_url: base64String } : m));
      } catch (err) {
        console.error("Error al subir foto", err);
      }
    };
    reader.readAsDataURL(file);
  };

  const handleScheduleCita = async (e) => {
    e.preventDefault();
    try {
      const isoDate = new Date(newCita.fecha_hora).toISOString();
      await api.post('/api/citas', { mascota_id: selectedMascotaId, fecha_hora: isoDate, motivo: newCita.motivo });
      setShowCitaModal(false);
      setNewCita({ fecha_hora: '', motivo: '' });
      toast.info("Cita solicitada. Te confirmaremos pronto.");
    } catch (err) {
      toast.error("No se pudo programar la cita.");
    }
  };

  return (
    <div className="space-y-8 animate-fade-in-up">
      <PageHeader 
        title="Portal del Paciente" 
        description="Gestión integral de la salud de tus mascotas" 
      />

      {loading ? (
        <TableSkeleton />
      ) : (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
          
          {/* Main Content: Pets */}
          <div className="lg:col-span-2 space-y-6">
            <h3 className="text-xl font-bold text-white mb-6 flex items-center">
              <Fingerprint className="w-5 h-5 mr-2 text-cyan-400" />
              Tus Mascotas Registradas
            </h3>

            {mascotas.length === 0 ? (
              <Card className="text-center py-12">
                <p className="text-slate-400">No tienes mascotas registradas aún. Por favor comunícate con recepción.</p>
              </Card>
            ) : (
              <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                {mascotas.map(mascota => (
                  <Card key={mascota.id} variant="spotlight" className="flex flex-col group p-6">
                    <div className="flex items-start justify-between mb-4">
                      <div className="flex items-center">
                        <div className="relative">
                          {mascota.foto_url ? (
                            <img src={mascota.foto_url} alt={mascota.nombre} className="w-16 h-16 rounded-2xl object-cover border border-cyan-500/30" />
                          ) : (
                            <div className="w-16 h-16 rounded-2xl bg-cyan-500/10 border border-cyan-500/30 flex items-center justify-center">
                              <Activity className="w-8 h-8 text-cyan-400 opacity-50" />
                            </div>
                          )}
                          <label className="absolute -bottom-2 -right-2 bg-slate-800 border border-slate-600 rounded-full p-1.5 cursor-pointer hover:bg-cyan-500 hover:border-cyan-400 transition-colors shadow-lg">
                            <Camera className="w-3 h-3 text-white" />
                            <input type="file" className="hidden" accept="image/*" onChange={(e) => handlePhotoUpload(mascota.id, e.target.files[0])} />
                          </label>
                        </div>
                        <div className="ml-4">
                          <h4 className="text-xl font-black text-white">{mascota.nombre}</h4>
                          <p className="text-sm text-cyan-400 font-medium capitalize">{mascota.especie} {mascota.raza ? `| ${mascota.raza}` : ''}</p>
                        </div>
                      </div>
                    </div>

                    <div className="mt-4 pt-4 border-t border-white/10 flex gap-2">
                      <Button 
                        variant="primary"
                        onClick={() => {
                          setSelectedMascotaId(mascota.id);
                          setShowCitaModal(true);
                        }}
                        className="w-full text-xs"
                      >
                        <Calendar className="w-4 h-4 mr-1" />
                        Agendar
                      </Button>
                    </div>
                  </Card>
                ))}
              </div>
            )}
          </div>

          {/* Sidebar: Reminders */}
          <div className="space-y-6">
            <h3 className="text-xl font-bold text-white mb-6 flex items-center">
              <Clock className="w-5 h-5 mr-2 text-fuchsia-400" />
              Notificaciones
            </h3>
            
            <div className="space-y-4">
              {recordatorios.length === 0 ? (
                <Card className="text-center py-8">
                  <p className="text-slate-500 text-sm">Todo al día.</p>
                </Card>
              ) : (
                recordatorios.map(rec => (
                  <Card key={rec.id} variant="default" className="p-4 border-l-4 border-l-fuchsia-500 hover:border-l-fuchsia-400 transition-colors">
                    <div className="flex justify-between items-start">
                      <div>
                        <h5 className="font-bold text-white text-sm">{rec.mensaje}</h5>
                        <p className="text-xs text-slate-400 mt-1">{new Date(rec.fecha_recordatorio).toLocaleDateString()}</p>
                      </div>
                      <StatusBadge status={rec.estado} />
                    </div>
                  </Card>
                ))
              )}
            </div>
            
            <Card variant="default" className="bg-gradient-to-br from-cyan-900/40 to-blue-900/40 border-cyan-500/20 mt-6 p-6">
              <div className="flex items-center mb-2">
                <AlertTriangle className="w-5 h-5 text-cyan-400 mr-2" />
                <h4 className="font-bold text-white">Línea de Emergencia</h4>
              </div>
              <p className="text-sm text-slate-300">Si tu mascota requiere atención urgente, contáctanos inmediatamente.</p>
              <p className="text-xl font-black text-cyan-400 mt-2">0800-SIRBULL</p>
            </Card>
          </div>
        </div>
      )}

      {/* Cita Modal */}
      <Modal isOpen={showCitaModal} onClose={() => setShowCitaModal(false)} title="Agendar Cita Médica" maxWidth="max-w-md">
        <form onSubmit={handleScheduleCita} className="space-y-4">
                    
          <Input 
            label="Fecha y Hora Sugerida" 
            type="datetime-local" 
            required 
            value={newCita.fecha_hora} 
            onChange={(e) => setNewCita({...newCita, fecha_hora: e.target.value})} 
          />
          <Input 
            label="Motivo de la Cita" 
            type="text" 
            required 
            placeholder="Ej. Vacunación anual, Consulta general..."
            value={newCita.motivo} 
            onChange={(e) => setNewCita({...newCita, motivo: e.target.value})} 
          />
          
          <div className="pt-4 flex justify-end gap-3">
            <Button type="button" variant="ghost" onClick={() => setShowCitaModal(false)}>Cancelar</Button>
            <Button type="submit" variant="primary">Solicitar Cita</Button>
          </div>
        </form>
      </Modal>

    </div>
  );
}
