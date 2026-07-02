import { useEffect, useState } from 'react'
import { BrowserRouter, Routes, Route, Link, useLocation, Navigate } from 'react-router-dom'
import api from './api/axiosConfig'
import { useAuthStore } from './store/authStore'
import { Activity, Calendar, Users, Package, LayoutDashboard, LogOut, ShoppingCart, BarChart2, ClipboardList } from 'lucide-react'
import Login from './pages/Login'
import Clientes from './pages/Clientes'
import Citas from './pages/Citas'
import Inventario from './pages/Inventario'
import Historial from './pages/Historial'
import Ventas from './pages/Ventas'
import Reportes from './pages/Reportes'
import Auditoria from './pages/Auditoria'
import Landing from './pages/Landing'
import PortalCliente from './pages/PortalCliente'
import BlogList from './pages/BlogList'
import BlogPost from './pages/BlogPost'
import StoreList from './pages/StoreList'
import { RoleGate } from './components/RoleGate'

// Layout Component with Sidebar
function Layout({ children }) {
  const location = useLocation();
  const isActive = (path) => location.pathname === path ? "bg-white/10 text-clinical-accent" : "hover:bg-white/5 text-gray-300";

  return (
    <div className="min-h-screen flex relative">
      {/* Sidebar */}
      <aside className="w-64 bg-slate-900/80 backdrop-blur-2xl border-r border-white/10 shadow-2xl text-white p-6 flex flex-col z-20">
        <h1 className="text-2xl font-bold mb-8 text-clinical-accent tracking-wider">SIRBULL PET</h1>
        <nav className="flex-1 space-y-2">
          <Link to="/dashboard" className={`flex items-center p-3 rounded-lg font-medium transition-colors ${isActive('/dashboard')}`}>
            <LayoutDashboard className="w-5 h-5 mr-3" /> Dashboard
          </Link>
          <Link to="/clientes" className={`flex items-center p-3 rounded-lg font-medium transition-colors ${isActive('/clientes')}`}>
            <Users className="w-5 h-5 mr-3" /> Clientes & Mascotas
          </Link>
          <Link to="/citas" className={`flex items-center p-3 rounded-lg font-medium transition-colors ${isActive('/citas')}`}>
            <Calendar className="w-5 h-5 mr-3" /> Agenda de Citas
          </Link>
          <Link to="/historial" className={`flex items-center p-3 rounded-lg font-medium transition-colors ${isActive('/historial')}`}>
            <Activity className="w-5 h-5 mr-3" /> Historial Clínico
          </Link>
          <Link to="/inventario" className={`flex items-center p-3 rounded-lg font-medium transition-colors ${isActive('/inventario')}`}>
            <Package className="w-5 h-5 mr-3" /> Inventario
          </Link>
          <Link to="/ventas" className={`flex items-center p-3 rounded-lg font-medium transition-colors ${isActive('/ventas')}`}>
            <ShoppingCart className="w-5 h-5 mr-3" /> Punto de Venta
          </Link>
          <RoleGate allowedRoles={['Administrador', 'Veterinario']}>
            <Link to="/reportes" className={`flex items-center p-3 rounded-lg font-medium transition-colors ${isActive('/reportes')}`}>
              <BarChart2 className="w-5 h-5 mr-3" /> Reportes
            </Link>
          </RoleGate>
          <RoleGate allowedRoles={['Administrador']}>
            <Link to="/auditoria" className={`flex items-center p-3 rounded-lg font-medium transition-colors ${isActive('/auditoria')}`}>
              <ClipboardList className="w-5 h-5 mr-3" /> Auditoría
            </Link>
          </RoleGate>
        </nav>
        <div className="mt-auto pt-6 border-t border-gray-700 flex items-center justify-between">
          <p className="text-sm text-gray-400">Panel Staff</p>
          <button 
            onClick={() => {
              useAuthStore.getState().logout()
              window.location.href = '/'
            }}
            className="p-2 text-gray-400 hover:text-red-400 hover:bg-white/5 rounded-lg transition-colors"
            title="Cerrar sesión"
          >
            <LogOut className="w-5 h-5" />
          </button>
        </div>
      </aside>

      {/* Main Content Area */}
      <main className="flex-1 p-8 overflow-y-auto">
        {children}
      </main>
    </div>
  )
}

// Dashboard Page Component
function Dashboard() {
  const [stats, setStats] = useState({ citas_hoy: 0, vacunas_pendientes: 0, alertas_stock: 0 });
  const [citas, setCitas] = useState([]);
  const [recordatorios, setRecordatorios] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const fetchData = async () => {
      try {
        const [statsRes, citasRes, recRes] = await Promise.all([
          api.get('/api/stats'),
          api.get('/api/citas/proximas'),
          api.get('/api/recordatorios')
        ]);
        setStats(statsRes.data);
        setCitas(citasRes.data);
        setRecordatorios(recRes.data);
      } catch (error) {
        console.error("Error fetching data from backend", error);
      } finally {
        setLoading(false);
      }
    };
    fetchData();
  }, []);

  if (loading) {
    return <div className="flex items-center justify-center h-full"><div className="animate-spin rounded-full h-12 w-12 border-b-2 border-clinical-blue"></div></div>;
  }

  return (
    <>
      <header className="mb-8">
        <h2 className="text-3xl font-bold text-gray-800">Panel de Control</h2>
        <p className="text-gray-500 mt-1">Resumen de operaciones del día (Conectado al Backend)</p>
      </header>

      {/* Stats Grid */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-6 mb-8">
        <div className="card-3d p-6 border-l-4 border-l-clinical-blue">
          <h3 className="text-gray-500 text-sm font-semibold uppercase tracking-wider">Citas de Hoy</h3>
          <p className="text-4xl font-bold text-gray-800 mt-2">{stats.citas_hoy}</p>
        </div>
        <div className="card-3d p-6 border-l-4 border-l-green-500">
          <h3 className="text-gray-500 text-sm font-semibold uppercase tracking-wider">Vacunas Pendientes</h3>
          <p className="text-4xl font-bold text-gray-800 mt-2">{stats.vacunas_pendientes}</p>
        </div>
        <div className="card-3d p-6 border-l-4 border-l-red-500">
          <h3 className="text-gray-500 text-sm font-semibold uppercase tracking-wider">Alertas de Stock</h3>
          <p className="text-4xl font-bold text-gray-800 mt-2">{stats.alertas_stock}</p>
        </div>
      </div>

      {/* Recent Activity */}
      <div className="glass-panel overflow-hidden relative z-10">
        <div className="p-6 border-b border-gray-200/50 bg-white/40">
          <h3 className="text-lg font-bold text-gray-800">Próximas Citas</h3>
        </div>
        <div className="p-0">
          <table className="w-full text-left">
            <thead className="bg-gray-50 text-gray-600 text-sm uppercase tracking-wider">
              <tr>
                <th className="p-4">Hora</th>
                <th className="p-4">Paciente (Mascota)</th>
                <th className="p-4">Propietario</th>
                <th className="p-4">Motivo</th>
                <th className="p-4">Estado</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-100/50 text-sm relative">
              {citas.map((cita) => (
                <tr key={cita.id} className="table-row-3d">
                  <td className="p-4 text-gray-800 font-medium">{cita.hora}</td>
                  <td className="p-4 text-clinical-blue font-semibold">{cita.mascota}</td>
                  <td className="p-4 text-gray-600">{cita.propietario}</td>
                  <td className="p-4 text-gray-600">{cita.motivo}</td>
                  <td className="p-4">
                    <span className="bg-yellow-100 text-yellow-800 px-3 py-1 rounded-full text-xs font-bold shadow-sm">
                      {cita.estado}
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Recordatorios de Vacunación */}
      <div className="glass-panel overflow-hidden mt-8 relative z-0">
        <div className="p-6 border-b border-orange-200/50 bg-gradient-to-r from-orange-50/80 to-transparent">
          <h3 className="text-lg font-bold text-orange-800 flex items-center drop-shadow-sm">
            <Calendar className="w-5 h-5 mr-2" />
            Alertas de Vacunación (Próximos 15 días)
          </h3>
        </div>
        <div className="p-0">
          <table className="w-full text-left">
            <thead className="bg-gray-50 text-gray-600 text-sm uppercase tracking-wider">
              <tr>
                <th className="p-4">Próxima Dosis</th>
                <th className="p-4">Vacuna</th>
                <th className="p-4">Paciente</th>
                <th className="p-4">Propietario / Teléfono</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-100/50 text-sm relative">
              {recordatorios.length === 0 ? (
                <tr>
                  <td colSpan="4" className="p-6 text-center text-gray-500">No hay vacunas próximas a vencer.</td>
                </tr>
              ) : (
                recordatorios.map((rec) => {
                  const isOverdue = new Date(rec.proxima_dosis) < new Date();
                  return (
                    <tr key={rec.vacuna_id} className="table-row-3d">
                      <td className="p-4">
                        <span className={`font-bold px-3 py-1 rounded-full text-xs shadow-sm ${isOverdue ? 'bg-red-500 text-white' : 'bg-orange-400 text-white'}`}>
                          {new Date(rec.proxima_dosis).toLocaleDateString()} {isOverdue && "(Vencida)"}
                        </span>
                      </td>
                      <td className="p-4 font-bold text-gray-800">{rec.tipo}</td>
                      <td className="p-4 text-clinical-blue font-semibold">{rec.mascota_nombre}</td>
                      <td className="p-4 text-gray-600">{rec.cliente_nombre} - <span className="font-mono text-xs bg-white/50 px-2 py-1 rounded">{rec.cliente_telefono}</span></td>
                    </tr>
                  )
                })
              )}
            </tbody>
          </table>
        </div>
      </div>
    </>
  )
}

function PlaceholderPage({ title }) {
  return (
    <div>
      <h2 className="text-3xl font-bold text-gray-800 mb-4">{title}</h2>
      <p className="text-gray-500">Módulo en construcción...</p>
    </div>
  )
}

// Protected Route Wrapper
function ProtectedRoute({ children }) {
  const isAuthenticated = useAuthStore(state => state.isAuthenticated);
  return isAuthenticated ? children : <Navigate to="/login" />;
}

function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/login" element={<Login />} />
        
        <Route path="/" element={<Landing />} />
        
        {/* Public Blog Routes */}
        <Route path="/blog" element={<BlogList />} />
        <Route path="/blog/:slug" element={<BlogPost />} />
        
        {/* Public Store Route */}
        <Route path="/tienda" element={<StoreList />} />
        
        {/* Protected Client Route */}
        <Route path="/portal" element={
          <ProtectedRoute>
            <RoleGate allowedRoles={['Cliente']}>
              <PortalCliente />
            </RoleGate>
          </ProtectedRoute>
        } />
        
        {/* Protected Staff Routes enclosed in Layout */}
        <Route path="/dashboard" element={
          <ProtectedRoute>
            <RoleGate allowedRoles={['Administrador', 'Veterinario', 'Recepcionista']}>
              <Layout><Dashboard /></Layout>
            </RoleGate>
          </ProtectedRoute>
        } />
        <Route path="/clientes" element={
          <ProtectedRoute>
            <Layout><Clientes /></Layout>
          </ProtectedRoute>
        } />
        <Route path="/citas" element={
          <ProtectedRoute>
            <Layout><Citas /></Layout>
          </ProtectedRoute>
        } />
        <Route path="/historial" element={
          <ProtectedRoute>
            <Layout><Historial /></Layout>
          </ProtectedRoute>
        } />
        <Route path="/inventario" element={
          <ProtectedRoute>
            <Layout><Inventario /></Layout>
          </ProtectedRoute>
        } />
        <Route path="/ventas" element={
          <ProtectedRoute>
            <Layout><Ventas /></Layout>
          </ProtectedRoute>
        } />
        <Route path="/reportes" element={
          <ProtectedRoute>
            <Layout><Reportes /></Layout>
          </ProtectedRoute>
        } />
        <Route path="/auditoria" element={
          <ProtectedRoute>
            <Layout><Auditoria /></Layout>
          </ProtectedRoute>
        } />
      </Routes>
    </BrowserRouter>
  )
}

export default App
