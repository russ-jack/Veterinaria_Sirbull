import { useState } from 'react'
import { useNavigate, Link } from 'react-router-dom'
import { useAuthStore } from '../store/authStore'
import api from '../api/axiosConfig'
import { Shield, Hexagon, ArrowLeft } from 'lucide-react'

export default function Login() {
  const [username, setUsername] = useState('admin')
  const [password, setPassword] = useState('admin123')
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)
  const navigate = useNavigate()
  
  const login = useAuthStore(state => state.login)

  const handleSubmit = async (e) => {
    e.preventDefault()
    setLoading(true)
    setError('')
    try {
      const formData = new URLSearchParams()
      formData.append('username', username)
      formData.append('password', password)
      
      const res = await api.post('/token', formData)
      login(res.data.access_token)
      const role = useAuthStore.getState().role
      if (role === 'Cliente') {
        navigate('/portal')
      } else {
        navigate('/dashboard')
      }
    } catch (err) {
      setError('Credenciales incorrectas o acceso denegado.')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="min-h-screen bg-[#06030F] flex flex-col items-center justify-center p-4 selection:bg-cyan-500 selection:text-white font-sans relative overflow-hidden">
      
      {/* Background Video */}
      <video 
        autoPlay 
        loop 
        muted 
        playsInline 
        className="absolute inset-0 w-full h-full object-cover opacity-20 pointer-events-none z-0 mix-blend-screen"
      >
        <source src="/fondo_veterinario.mp4" type="video/mp4" />
      </video>

      {/* Deep Background Effects */}
      <div className="absolute inset-0 pointer-events-none z-0">
        <div className="absolute inset-0 bg-grid-white opacity-[0.02]"></div>
        <div className="absolute top-[20%] left-[20%] w-[400px] h-[400px] rounded-full bg-cyan-600/20 blur-[150px] mix-blend-screen"></div>
        <div className="absolute bottom-[20%] right-[20%] w-[400px] h-[400px] rounded-full bg-purple-600/20 blur-[150px] mix-blend-screen"></div>
      </div>

      {/* Top Nav Back Link */}
      <div className="absolute top-0 w-full p-6 z-20 flex justify-between items-center max-w-7xl mx-auto">
        <Link to="/" className="flex items-center text-slate-400 hover:text-white transition-colors text-sm font-bold tracking-widest uppercase">
          <ArrowLeft className="w-4 h-4 mr-2" /> Volver al Inicio
        </Link>
      </div>

      <div className="w-full max-w-md z-10 animate-fade-in-up">
        {/* Logo Area */}
        <div className="flex flex-col items-center justify-center mb-8">
          <div className="relative mb-4">
            <div className="absolute inset-0 bg-cyan-500 blur-md opacity-40"></div>
            <Hexagon className="relative w-12 h-12 text-cyan-400 fill-cyan-400/20" />
          </div>
          <h1 className="text-3xl font-extrabold text-white tracking-widest uppercase">SIRBULL PET</h1>
          <p className="text-slate-500 mt-1 text-xs font-mono uppercase tracking-widest">Protocolo de Autenticación</p>
        </div>

        {/* Login Card matching RegisterModal styling */}
        <div className="bg-[#0f0a1c] border border-cyan-500/20 rounded-3xl shadow-[0_0_50px_rgba(0,0,0,0.5)] overflow-hidden">
          <div className="px-6 py-5 border-b border-white/5 flex justify-between items-center bg-white/5">
            <h2 className="text-xl font-bold text-white flex items-center tracking-tight">
              <Shield className="w-5 h-5 text-cyan-400 mr-2"/> Iniciar Sesión
            </h2>
          </div>
          
          <div className="p-8">
            <form onSubmit={handleSubmit} className="space-y-6">
              
              <div>
                <label className="block text-[10px] font-bold text-slate-400 uppercase tracking-widest mb-2">Usuario / ID</label>
                <input 
                  type="text" 
                  value={username}
                  onChange={(e) => setUsername(e.target.value)}
                  className="w-full bg-black/50 border border-white/10 rounded-xl px-4 py-3 text-white focus:ring-1 focus:ring-cyan-500 focus:border-cyan-500 outline-none transition-all font-mono"
                  required
                />
              </div>
              
              <div>
                <label className="block text-[10px] font-bold text-slate-400 uppercase tracking-widest mb-2">Contraseña / Passphrase</label>
                <input 
                  type="password" 
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  className="w-full bg-black/50 border border-white/10 rounded-xl px-4 py-3 text-white focus:ring-1 focus:ring-cyan-500 focus:border-cyan-500 outline-none transition-all font-mono tracking-widest"
                  required
                />
              </div>

              {error && (
                <div className="p-3 rounded-lg bg-red-500/10 text-red-400 text-sm font-medium border border-red-500/20 flex items-center">
                  <div className="w-2 h-2 rounded-full bg-red-500 animate-ping mr-3"></div>
                  {error}
                </div>
              )}

              <button 
                type="submit" 
                disabled={loading}
                className="w-full bg-cyan-500 hover:bg-cyan-400 text-slate-900 font-extrabold py-3 px-4 rounded-xl transition-all flex justify-center items-center shadow-[0_0_20px_rgba(34,211,238,0.3)] mt-8"
              >
                {loading ? (
                  <div className="flex items-center">
                    <div className="animate-spin rounded-full h-4 w-4 border-b-2 border-slate-900 mr-2"></div>
                    AUTENTICANDO...
                  </div>
                ) : (
                  'ACCEDER'
                )}
              </button>
            </form>
          </div>
        </div>
        
        {/* Footer info */}
        <div className="text-center mt-6">
          <p className="text-xs text-slate-600 font-mono">Terminal encriptada de extremo a extremo.</p>
        </div>
      </div>
    </div>
  )
}
