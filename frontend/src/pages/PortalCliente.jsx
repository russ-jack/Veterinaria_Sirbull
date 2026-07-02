import React, { useEffect, useState, useRef } from 'react';
import { Link } from 'react-router-dom';
import { useAuthStore } from '../store/authStore';
import api from '../api/axiosConfig';
import { LogOut, Activity, Clock, AlertTriangle, ShieldCheck, Hexagon, Fingerprint, Home, ShoppingCart, Calendar, FileText, Camera } from 'lucide-react';

// Spotlight Card
function SpotlightCard({ children, className = '' }) {
  const divRef = useRef(null);
  const [position, setPosition] = useState({ x: 0, y: 0 });
  const [opacity, setOpacity] = useState(0);

  const handleMouseMove = (e) => {
    if (!divRef.current) return;
    const rect = divRef.current.getBoundingClientRect();
    setPosition({ x: e.clientX - rect.left, y: e.clientY - rect.top });
  };

  return (
    <div
      ref={divRef}
      onMouseMove={handleMouseMove}
      onMouseEnter={() => setOpacity(1)}
      onMouseLeave={() => setOpacity(0)}
      className={`relative overflow-hidden rounded-3xl bg-slate-900 border border-white/10 transition-all duration-500 perspective-1000 ${className}`}
    >
      <div
        className="pointer-events-none absolute -inset-px opacity-0 transition-opacity duration-300 z-10"
        style={{
          opacity,
          background: `radial-gradient(600px circle at ${position.x}px ${position.y}px, rgba(168, 85, 247, 0.15), transparent 40%)`,
        }}
      />
      <div className="relative z-20 h-full w-full">{children}</div>
    </div>
  );
}

export default function PortalCliente() {
  const [mascotas, setMascotas] = useState([]);
  const [recordatorios, setRecordatorios] = useState([]);
  const [loading, setLoading] = useState(true);
  const { logout, username } = useAuthStore();

  // States for Cita Modal
  const [showCitaModal, setShowCitaModal] = useState(false);
  const [selectedMascotaId, setSelectedMascotaId] = useState(null);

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
    
    // Read file as Base64
    const reader = new FileReader();
    reader.onloadend = async () => {
      const base64String = reader.result;
      try {
        await api.put(`/api/mascotas/${mascotaId}/foto`, { foto_base64: base64String });
        // Update local state
        setMascotas(prev => prev.map(m => m.id === mascotaId ? { ...m, foto_url: base64String } : m));
      } catch (err) {
        console.error("Error al subir foto", err);
      }
    };
    reader.readAsDataURL(file);
  };

  return (
    <div className="min-h-screen bg-slate-950 font-sans selection:bg-fuchsia-500 selection:text-white pb-20 text-slate-300 relative overflow-hidden">
      
      {/* Background Video */}
      <video 
        autoPlay 
        loop 
        muted 
        playsInline 
        className="fixed inset-0 w-full h-full object-cover opacity-20 pointer-events-none z-0 mix-blend-screen"
      >
        <source src="/fondo_veterinario.mp4" type="video/mp4" />
      </video>

      {/* Dark Grid Background */}
      <div className="fixed inset-0 bg-grid-white opacity-[0.03] pointer-events-none z-0"></div>
      
      {/* Orbs */}
      <div className="fixed top-[-20%] right-[-10%] w-[600px] h-[600px] rounded-full bg-cyan-600/10 blur-[150px] pointer-events-none z-0"></div>
      <div className="fixed bottom-[-10%] left-[-10%] w-[500px] h-[500px] rounded-full bg-fuchsia-600/10 blur-[150px] pointer-events-none z-0"></div>

      {/* Top Navigation */}
      <nav className="relative z-50 border-b border-white/10 bg-slate-950/50 backdrop-blur-2xl">
        <div className="max-w-7xl mx-auto flex justify-between items-center px-4 h-20">
          <Link to="/" className="flex items-center animate-slide-in-left group">
             <div className="p-2 rounded-xl mr-3 bg-gradient-to-br from-fuchsia-500 to-purple-600 shadow-[0_0_20px_rgba(217,70,239,0.4)] group-hover:scale-110 transition-transform">
                <Hexagon className="w-6 h-6 text-white" />
              </div>
            <span className="text-xl font-bold tracking-widest text-white uppercase group-hover:text-fuchsia-400 transition-colors">Terminal_Cliente</span>
          </Link>
          <div className="flex items-center space-x-4 animate-fade-in-up">
            {username && (
              <div className="hidden md:flex items-center px-4 py-2 bg-slate-900/50 border border-fuchsia-500/20 rounded-full text-xs font-mono tracking-widest text-fuchsia-400">
                USUARIO: {username.toUpperCase()}
              </div>
            )}
            <Link to="/" className="hidden md:flex items-center text-sm font-bold tracking-widest text-slate-400 hover:text-white transition-colors bg-white/5 hover:bg-white/10 border border-white/10 px-5 py-2 rounded-full">
              <Home className="w-4 h-4 mr-2" /> Inicio
            </Link>
            <Link to="/tienda" className="flex items-center text-sm font-bold tracking-widest text-cyan-400 hover:text-white transition-colors bg-cyan-900/20 hover:bg-cyan-900/40 border border-cyan-500/30 px-5 py-2 rounded-full">
              <ShoppingCart className="w-4 h-4 mr-2" /> Tienda
            </Link>
            <button onClick={() => { logout(); window.location.href='/'; }} className="flex items-center text-sm font-bold tracking-widest text-slate-400 hover:text-red-400 transition-colors bg-white/5 hover:bg-white/10 border border-white/10 px-5 py-2 rounded-full">
              <LogOut className="w-4 h-4 md:mr-2" /> <span className="hidden md:inline">Desconectar</span>
            </button>
          </div>
        </div>
      </nav>

      {/* Content */}
      <div className="relative z-10 max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 mt-12">
        
        <div className="flex items-center justify-between mb-12 animate-fade-in-up">
          <div>
            <h1 className="text-4xl font-extrabold text-white tracking-tighter">Sujetos Activos</h1>
            <p className="text-slate-500 mt-2 font-mono text-sm uppercase tracking-widest">Datos Biométricos y Alertas</p>
          </div>
          <div className="hidden md:flex items-center space-x-2 px-4 py-2 bg-white/5 border border-white/10 rounded-full backdrop-blur-md">
            <div className="w-2 h-2 rounded-full bg-cyan-400 animate-pulse"></div>
            <span className="text-xs font-mono text-cyan-400 uppercase tracking-widest">Sincronización Activa</span>
          </div>
        </div>
        
        {loading ? (
          /* Dark Skeleton Loaders */
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
            {[1, 2].map(i => (
              <div key={i} className="rounded-3xl bg-slate-900 border border-white/5 overflow-hidden flex flex-col h-[500px] animate-pulse">
                <div className="bg-slate-800 h-40 w-full relative overflow-hidden">
                  <div className="absolute inset-0 bg-gradient-to-r from-transparent via-white/5 to-transparent -translate-x-full animate-[shimmer_2s_infinite]"></div>
                </div>
                <div className="p-8 flex-1 bg-slate-900/50">
                  <div className="h-4 bg-slate-800 rounded w-1/3 mb-8"></div>
                  <div className="space-y-4">
                    <div className="h-20 bg-slate-800/50 rounded-2xl w-full border border-white/5"></div>
                    <div className="h-20 bg-slate-800/50 rounded-2xl w-full border border-white/5"></div>
                  </div>
                </div>
              </div>
            ))}
          </div>
        ) : mascotas.length === 0 ? (
          /* Empty State */
          <div className="text-center p-20 rounded-3xl bg-slate-900 border border-white/10 border-dashed animate-fade-in-up">
            <Fingerprint className="w-24 h-24 text-slate-700 mx-auto mb-6" />
            <h3 className="text-2xl font-bold text-white">No se detectaron sujetos</h3>
            <p className="text-slate-500 mt-3 max-w-md mx-auto">Por favor, contacta a la instalación central para vincular tus activos biológicos a este terminal.</p>
          </div>
        ) : (
          /* Pets Grid */
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
            {mascotas.map((m, index) => {
              const mascotaRecs = recordatorios.filter(r => r.mascota_nombre === m.nombre);
              const delayClass = `delay-${(index + 1) * 100}`;
              
              return (
                <SpotlightCard key={m.id} className={`flex flex-col h-full animate-fade-in-up ${delayClass}`}>
                  
                  {/* Subject Header */}
                  <div className="relative p-8 text-center text-white overflow-hidden border-b border-white/10">
                    <div className="absolute inset-0 bg-gradient-to-br from-slate-800 to-slate-900"></div>
                    <div className="absolute inset-0 bg-[url('https://www.transparenttextures.com/patterns/cubes.png')] opacity-10 mix-blend-overlay"></div>
                    
                    <div className="relative z-10 flex flex-col items-center">
                      <div className="relative group/avatar">
                        <div className="w-24 h-24 bg-slate-950 rounded-full border-2 border-white/20 mb-4 flex items-center justify-center shadow-[0_0_30px_rgba(255,255,255,0.05)] overflow-hidden relative">
                          {m.foto_url ? (
                            <img src={m.foto_url} alt={m.nombre} className="w-full h-full object-cover" />
                          ) : (
                            <span className="text-4xl font-extrabold bg-clip-text text-transparent bg-gradient-to-br from-fuchsia-400 to-cyan-400">{m.nombre.charAt(0)}</span>
                          )}
                          
                          {/* Hover Overlay for Camera */}
                          <label className="absolute inset-0 bg-black/60 flex items-center justify-center opacity-0 group-hover/avatar:opacity-100 transition-opacity cursor-pointer">
                            <Camera className="w-8 h-8 text-white" />
                            <input 
                              type="file" 
                              className="hidden" 
                              accept="image/*"
                              onChange={(e) => handlePhotoUpload(m.id, e.target.files[0])}
                            />
                          </label>
                        </div>
                      </div>
                      <h3 className="text-2xl font-bold tracking-tight mb-1">{m.nombre}</h3>
                      <div className="flex items-center space-x-2 text-slate-400 text-xs font-mono uppercase tracking-widest bg-slate-950 px-3 py-1 rounded-full border border-white/10 mb-4">
                        <span>{m.especie}</span>
                        {m.raza && <><span className="w-1 h-1 rounded-full bg-cyan-500"></span><span>{m.raza}</span></>}
                      </div>
                      <button 
                        onClick={() => {
                          setSelectedMascotaId(m.id);
                          setShowCitaModal(true);
                        }}
                        className="px-4 py-2 bg-white/5 border border-cyan-500/30 text-cyan-400 hover:bg-cyan-500 hover:text-slate-900 font-bold rounded-xl transition-all shadow-[0_0_10px_rgba(34,211,238,0.1)] hover:shadow-[0_0_20px_rgba(34,211,238,0.4)] flex items-center text-sm"
                      >
                        <Calendar className="w-4 h-4 mr-2" /> Agendar Cita
                      </button>
                    </div>
                  </div>

                  {/* Subject Timeline */}
                  <div className="p-8 flex-1 bg-slate-950/30">
                    <h4 className="text-xs font-bold text-slate-500 uppercase tracking-widest mb-8 flex items-center">
                      <Activity className="w-4 h-4 mr-2 text-fuchsia-500" /> Línea de Tiempo Médica
                    </h4>
                    
                    {mascotaRecs.length > 0 ? (
                      <div className="relative border-l border-slate-700 ml-2 space-y-8">
                        {mascotaRecs.map((r, i) => {
                          const isOverdue = new Date(r.proxima_dosis) < new Date();
                          return (
                            <div key={r.vacuna_id} className="relative pl-8 group">
                              {/* Timeline dot */}
                              <div className={`absolute -left-[5px] top-1.5 w-2 h-2 rounded-full shadow-[0_0_10px_currentColor] ${isOverdue ? 'bg-red-500 text-red-500 animate-pulse' : 'bg-cyan-500 text-cyan-500'}`}></div>
                              
                              {/* Event Card */}
                              <div className={`p-5 rounded-2xl border transition-all duration-300 ${isOverdue ? 'bg-red-500/5 border-red-500/20 group-hover:border-red-500/40' : 'bg-white/5 border-white/10 group-hover:border-white/20'}`}>
                                <div className="flex items-start justify-between">
                                  <div>
                                    <p className="font-bold text-white text-sm">{r.tipo}</p>
                                    <p className={`text-xs mt-2 font-mono flex items-center ${isOverdue ? 'text-red-400' : 'text-slate-400'}`}>
                                      <Clock className="w-3 h-3 mr-2 opacity-70" />
                                      {r.proxima_dosis}
                                    </p>
                                  </div>
                                  {isOverdue && (
                                    <AlertTriangle className="w-5 h-5 text-red-500 shrink-0 drop-shadow-[0_0_8px_rgba(239,68,68,0.8)]" />
                                  )}
                                </div>
                                {isOverdue && (
                                  <div className="mt-4 pt-4 border-t border-red-500/10">
                                    <span className="text-[10px] font-bold text-red-400 uppercase tracking-widest flex items-center">
                                      <div className="w-1.5 h-1.5 rounded-full bg-red-500 mr-2 animate-ping"></div>
                                      Acción Requerida
                                    </span>
                                  </div>
                                )}
                              </div>
                            </div>
                          )
                        })}
                      </div>
                    ) : (
                      <div className="text-center p-8 bg-cyan-900/10 border border-cyan-500/20 rounded-3xl">
                        <ShieldCheck className="w-12 h-12 text-cyan-500 mx-auto mb-4 drop-shadow-[0_0_15px_rgba(34,211,238,0.5)]" />
                        <h4 className="font-bold text-cyan-400 uppercase tracking-widest text-sm mb-1">Sistema Óptimo</h4>
                        <p className="text-xs text-slate-400">No hay intervenciones pendientes.</p>
                      </div>
                    )}
                  </div>
                </SpotlightCard>
              )
            })}
          </div>
        )}
      </div>

      {/* Cita Modal */}
      {showCitaModal && (
        <CitaModal 
          mascotaId={selectedMascotaId} 
          onClose={() => {
            setShowCitaModal(false);
            setSelectedMascotaId(null);
          }} 
        />
      )}
    </div>
  );
}

// Cita Modal Component
function CitaModal({ mascotaId, onClose }) {
  const [formData, setFormData] = useState({
    fecha_hora: '',
    motivo: ''
  });
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setLoading(true);
    setError('');
    
    // Formatear datetime-local a string ISO si es necesario, o enviarlo directo si el backend lo acepta
    try {
      // Formateamos un poco la fecha si se requiere ISO (dependiendo de FastAPI)
      const formattedDate = new Date(formData.fecha_hora).toISOString();
      
      await api.post('/api/citas', {
        fecha_hora: formattedDate,
        motivo: formData.motivo,
        mascota_id: mascotaId
      });
      
      setSuccess(true);
      setTimeout(() => {
        onClose();
      }, 2000);
      
    } catch (err) {
      setError(err.response?.data?.detail || "Error al agendar la cita");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="fixed inset-0 z-[100] flex items-center justify-center p-4">
      <div className="absolute inset-0 bg-slate-950/80 backdrop-blur-sm animate-fade-in" onClick={onClose}></div>
      <div className="relative bg-[#0f0a1c] border border-cyan-500/30 rounded-3xl w-full max-w-md overflow-hidden shadow-[0_0_50px_rgba(6,182,212,0.2)] animate-modal-bounce">
        
        <div className="px-6 py-5 border-b border-white/5 flex justify-between items-center bg-white/5">
          <h2 className="text-xl font-bold text-white flex items-center tracking-tight">
            <Calendar className="w-5 h-5 text-cyan-400 mr-2"/> Agendar Cita
          </h2>
          <button onClick={onClose} className="text-slate-500 hover:text-white transition-colors w-8 h-8 flex items-center justify-center rounded-full hover:bg-white/10">&times;</button>
        </div>

        <div className="p-6">
          {success ? (
            <div className="text-center py-8">
              <div className="w-16 h-16 rounded-full bg-green-500/20 flex items-center justify-center mx-auto mb-4 border border-green-500/50">
                <Calendar className="w-8 h-8 text-green-400" />
              </div>
              <h3 className="text-xl font-bold text-white mb-2">¡Cita Agendada!</h3>
              <p className="text-slate-400 text-sm">Tu información ha sido enviada al veterinario.</p>
            </div>
          ) : (
            <form onSubmit={handleSubmit} className="space-y-5">
              <div>
                <label className="block text-xs font-bold text-slate-400 uppercase tracking-widest mb-2">Fecha y Hora Propuesta</label>
                <input 
                  type="datetime-local" 
                  required
                  className="w-full bg-black/50 border border-white/10 rounded-xl px-4 py-3 text-white focus:ring-1 focus:ring-cyan-500 focus:border-cyan-500 outline-none transition-all [color-scheme:dark]" 
                  value={formData.fecha_hora} 
                  onChange={e => setFormData({...formData, fecha_hora: e.target.value})} 
                />
              </div>
              
              <div>
                <label className="block text-xs font-bold text-slate-400 uppercase tracking-widest mb-2 flex items-center">
                  <FileText className="w-3 h-3 mr-1" /> Síntomas / Motivo
                </label>
                <textarea 
                  required
                  rows="4"
                  placeholder="Describe detalladamente qué le ocurre a tu mascota o a qué viene..."
                  className="w-full bg-black/50 border border-white/10 rounded-xl px-4 py-3 text-white focus:ring-1 focus:ring-cyan-500 focus:border-cyan-500 outline-none transition-all resize-none placeholder-slate-600" 
                  value={formData.motivo} 
                  onChange={e => setFormData({...formData, motivo: e.target.value})} 
                ></textarea>
              </div>

              {error && <div className="p-3 rounded-lg bg-red-500/10 text-red-400 text-sm font-medium border border-red-500/20">{error}</div>}

              <button 
                type="submit" 
                disabled={loading} 
                className="w-full py-3.5 mt-2 rounded-xl bg-cyan-500 text-slate-900 font-extrabold hover:bg-cyan-400 transition-all shadow-[0_0_20px_rgba(34,211,238,0.3)] flex justify-center items-center"
              >
                {loading ? 'ENVIANDO...' : 'CONFIRMAR CITA'}
              </button>
            </form>
          )}
        </div>
      </div>
    </div>
  );
}
