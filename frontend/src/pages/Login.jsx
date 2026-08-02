import { useState } from 'react'
import { useNavigate, Link } from 'react-router-dom'
import { useAuthStore } from '../store/authStore'
import api from '../api/axiosConfig'
import { Shield, Hexagon, ArrowLeft, Mail, Lock, User } from 'lucide-react'
import Card from '../components/ui/Card'
import Button from '../components/ui/Button'
import Input from '../components/ui/Input'
import Modal from '../components/ui/Modal'

export default function Login() {
  const [username, setUsername] = useState('admin')
  const [password, setPassword] = useState('admin123')
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)
  const [showForgotModal, setShowForgotModal] = useState(false)
  const [forgotEmail, setForgotEmail] = useState('')
  const [forgotMsg, setForgotMsg] = useState('')
  const [forgotLoading, setForgotLoading] = useState(false)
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

      const res = await api.post('/token', formData, {
        headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
      })

      const token = res?.data?.access_token
      if (!token) {
        throw new Error('No se recibió token')
      }

      login(token)

      const role = useAuthStore.getState().role
      if (role === 'Cliente') {
        navigate('/portal', { replace: true })
      } else {
        navigate('/dashboard', { replace: true })
      }
    } catch (err) {
      console.error('Login error', err)
      setError('Credenciales incorrectas o acceso denegado.')
    } finally {
      setLoading(false)
    }
  }

  const handleForgotSubmit = async (e) => {
    e.preventDefault()
    setForgotLoading(true)
    setForgotMsg('')
    try {
      const res = await api.post('/api/recuperar-password', { email: forgotEmail })
      setForgotMsg(res.data.detail || 'Si el correo está registrado, recibirás un enlace.')
    } catch (err) {
      setForgotMsg('Error al procesar la solicitud.')
    } finally {
      setForgotLoading(false)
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
        <Card variant="spotlight">
          <div className="px-6 py-5 border-b border-white/5 flex justify-between items-center bg-white/5">
            <h2 className="text-xl font-bold text-white flex items-center tracking-tight">
              <Shield className="w-5 h-5 text-cyan-400 mr-2"/> Iniciar Sesión
            </h2>
          </div>
          
          <div className="p-8">
            <form onSubmit={handleSubmit} className="space-y-6">
              
              <Input
                label="Usuario / ID"
                type="text"
                value={username}
                onChange={(e) => setUsername(e.target.value)}
                required
                icon={User}
              />
              
              <Input
                label="Contraseña / Passphrase"
                type="password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                required
                icon={Lock}
              />

              {error && (
                <div className="p-3 rounded-lg bg-red-500/10 text-red-400 text-sm font-medium border border-red-500/20 flex items-center">
                  <div className="w-2 h-2 rounded-full bg-red-500 animate-ping mr-3"></div>
                  {error}
                </div>
              )}

              <div className="flex justify-end">
                <button 
                  type="button"
                  onClick={() => setShowForgotModal(true)}
                  className="text-xs font-bold text-cyan-400 hover:text-cyan-300 transition-colors outline-none"
                >
                  ¿Olvidaste tu contraseña?
                </button>
              </div>

              <div className="pt-2">
                <Button 
                  type="submit" 
                  variant="primary" 
                  className="w-full py-3" 
                  isLoading={loading}
                >
                  ACCEDER
                </Button>
              </div>
            </form>
          </div>
        </Card>
        
        {/* Footer info */}
        <div className="text-center mt-6">
          <p className="text-xs text-slate-600 font-mono">Terminal encriptada de extremo a extremo.</p>
        </div>
      </div>

      {/* Forgot Password Modal */}
      <Modal isOpen={showForgotModal} onClose={() => setShowForgotModal(false)} title="Recuperar Contraseña">
        <form onSubmit={handleForgotSubmit} className="space-y-4">
          <Input 
            label="Ingresa tu Email"
            type="email" 
            required
            value={forgotEmail}
            onChange={e => setForgotEmail(e.target.value)}
            icon={Mail}
          />
          {forgotMsg && (
            <div className="p-3 rounded-lg bg-cyan-500/10 text-cyan-400 text-sm font-medium border border-cyan-500/20">
              {forgotMsg}
            </div>
          )}
          <div className="flex justify-end space-x-3 pt-4">
            <Button type="button" variant="ghost" onClick={() => setShowForgotModal(false)}>
              Cancelar
            </Button>
            <Button type="submit" variant="primary" isLoading={forgotLoading}>
              Recuperar
            </Button>
          </div>
        </form>
      </Modal>
    </div>
  )
}
