import { useState, useEffect } from 'react'
import api from '../api/axiosConfig'
import { BarChart2, Calendar, Download, TrendingUp, Package, Users, Activity } from 'lucide-react'
import { 
  AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer,
  BarChart, Bar, Legend,
  LineChart, Line,
  PieChart, Pie, Cell
} from 'recharts'
import jsPDF from 'jspdf'
import 'jspdf-autotable'

export default function Reportes() {
  const [ventas, setVentas] = useState([])
  const [productos, setProductos] = useState([])
  const [citas, setCitas] = useState([])
  const [demografia, setDemografia] = useState([])
  
  const [loading, setLoading] = useState(true)
  
  const today = new Date()
  const thirtyDaysAgo = new Date()
  thirtyDaysAgo.setDate(today.getDate() - 30)
  
  const [fechaInicio, setFechaInicio] = useState(thirtyDaysAgo.toISOString().split('T')[0])
  const [fechaFin, setFechaFin] = useState(today.toISOString().split('T')[0])

  const fetchReportes = async () => {
    setLoading(true)
    try {
      const params = { fecha_inicio: fechaInicio, fecha_fin: fechaFin }
      const [vRes, pRes, cRes, dRes] = await Promise.all([
        api.get('/api/reportes/ventas', { params }),
        api.get('/api/reportes/productos', { params }),
        api.get('/api/reportes/citas', { params }),
        api.get('/api/reportes/demografia') // Demografía es general, no suele filtrarse por fecha
      ])
      
      setVentas(vRes.data)
      setProductos(pRes.data)
      setCitas(cRes.data)
      setDemografia(dRes.data)
    } catch (err) {
      console.error("Error cargando reportes:", err)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    fetchReportes()
  }, [fechaInicio, fechaFin])

  const COLORS = ['#2563eb', '#3b82f6', '#60a5fa', '#93c5fd', '#bfdbfe']

  const exportPDF = () => {
    const doc = new jsPDF()
    doc.setFontSize(18)
    doc.text("Clínica Veterinaria Sirbull", 14, 20)
    
    doc.setFontSize(14)
    doc.text("Reporte de Desempeño y Analíticas", 14, 30)
    
    doc.setFontSize(10)
    doc.text(`Período: ${fechaInicio} a ${fechaFin}`, 14, 38)
    doc.text(`Generado el: ${new Date().toLocaleString()}`, 14, 43)

    // Tabla de Ventas
    const totalVentas = ventas.reduce((acc, curr) => acc + curr.total, 0)
    doc.setFontSize(12)
    doc.text(`Resumen de Ingresos Totales: $${totalVentas.toFixed(2)}`, 14, 53)

    const ventasRows = ventas.map(v => [v.fecha, `$${v.total.toFixed(2)}`])
    doc.autoTable({
      head: [["Fecha", "Total Ingresos"]],
      body: ventasRows,
      startY: 60,
      theme: 'grid',
      headStyles: { fillColor: [37, 99, 235] }
    })

    // Tabla Top Productos
    const finalY = doc.lastAutoTable.finalY || 60
    doc.text("Top Productos Más Vendidos", 14, finalY + 15)
    
    const prodRows = productos.map(p => [p.nombre, p.cantidad])
    doc.autoTable({
      head: [["Producto", "Cantidad Vendida"]],
      body: prodRows,
      startY: finalY + 20,
      theme: 'grid',
      headStyles: { fillColor: [37, 99, 235] }
    })

    doc.save(`Reporte_Sirbull_${fechaInicio}_a_${fechaFin}.pdf`)
  }

  return (
    <div className="space-y-6 relative z-10">
      <div className="flex flex-col md:flex-row justify-between items-start md:items-center gap-4">
        <div>
          <h2 className="text-3xl font-bold text-gray-800 flex items-center">
            <BarChart2 className="w-8 h-8 mr-3 text-clinical-blue drop-shadow-sm" />
            Reportes y Analíticas
          </h2>
          <p className="text-gray-500 mt-1">Dashboard de inteligencia de negocios</p>
        </div>
        
        <div className="flex flex-wrap items-center gap-3 glass-panel p-2">
          <div className="flex items-center space-x-2 bg-white/50 rounded-lg px-3 py-1">
            <Calendar className="w-4 h-4 text-clinical-blue" />
            <input 
              type="date" 
              value={fechaInicio} 
              onChange={e => setFechaInicio(e.target.value)}
              className="bg-transparent border-none text-sm font-bold text-gray-700 outline-none"
            />
            <span className="text-gray-400">-</span>
            <input 
              type="date" 
              value={fechaFin} 
              onChange={e => setFechaFin(e.target.value)}
              className="bg-transparent border-none text-sm font-bold text-gray-700 outline-none"
            />
          </div>
          <button onClick={exportPDF} className="btn-3d flex items-center py-2 px-4 shadow-md">
            <Download className="w-4 h-4 mr-2" />
            Exportar PDF
          </button>
        </div>
      </div>

      {loading ? (
        <div className="flex justify-center p-20"><div className="animate-spin rounded-full h-12 w-12 border-b-4 border-clinical-blue drop-shadow-md"></div></div>
      ) : (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          
          {/* Gráfico 1: Ventas en el tiempo (Area) */}
          <div className="glass-panel p-6">
            <h3 className="font-bold text-lg text-gray-800 mb-4 flex items-center drop-shadow-sm">
              <TrendingUp className="w-5 h-5 mr-2 text-green-500" />
              Evolución de Ingresos ($)
            </h3>
            <div className="h-[300px] w-full">
              {ventas.length === 0 ? (
                <div className="h-full flex items-center justify-center text-gray-400">Sin datos en este rango</div>
              ) : (
                <ResponsiveContainer width="100%" height="100%">
                  <AreaChart data={ventas} margin={{ top: 10, right: 30, left: 0, bottom: 0 }}>
                    <defs>
                      <linearGradient id="colorTotal" x1="0" y1="0" x2="0" y2="1">
                        <stop offset="5%" stopColor="#2563eb" stopOpacity={0.8}/>
                        <stop offset="95%" stopColor="#2563eb" stopOpacity={0}/>
                      </linearGradient>
                    </defs>
                    <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#e2e8f0" />
                    <XAxis dataKey="fecha" tick={{fill: '#64748b', fontSize: 12}} axisLine={false} tickLine={false} />
                    <YAxis tick={{fill: '#64748b', fontSize: 12}} axisLine={false} tickLine={false} tickFormatter={(val) => `$${val}`} />
                    <Tooltip contentStyle={{ borderRadius: '12px', border: 'none', boxShadow: '0 10px 15px -3px rgb(0 0 0 / 0.1)' }} />
                    <Area type="monotone" dataKey="total" stroke="#2563eb" strokeWidth={3} fillOpacity={1} fill="url(#colorTotal)" />
                  </AreaChart>
                </ResponsiveContainer>
              )}
            </div>
          </div>

          {/* Gráfico 2: Top Productos (Bar) */}
          <div className="glass-panel p-6">
            <h3 className="font-bold text-lg text-gray-800 mb-4 flex items-center drop-shadow-sm">
              <Package className="w-5 h-5 mr-2 text-indigo-500" />
              Top 10 Productos Más Vendidos
            </h3>
            <div className="h-[300px] w-full">
              {productos.length === 0 ? (
                <div className="h-full flex items-center justify-center text-gray-400">Sin datos en este rango</div>
              ) : (
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={productos} layout="vertical" margin={{ top: 0, right: 30, left: 40, bottom: 0 }}>
                    <CartesianGrid strokeDasharray="3 3" horizontal={false} stroke="#e2e8f0" />
                    <XAxis type="number" hide />
                    <YAxis dataKey="nombre" type="category" axisLine={false} tickLine={false} tick={{fill: '#475569', fontSize: 11}} width={120} />
                    <Tooltip cursor={{fill: 'transparent'}} contentStyle={{ borderRadius: '12px', border: 'none', boxShadow: '0 10px 15px -3px rgb(0 0 0 / 0.1)' }} />
                    <Bar dataKey="cantidad" fill="#60a5fa" radius={[0, 4, 4, 0]} barSize={20}>
                      {productos.map((entry, index) => (
                        <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                      ))}
                    </Bar>
                  </BarChart>
                </ResponsiveContainer>
              )}
            </div>
          </div>

          {/* Gráfico 3: Citas por Mes (Line) */}
          <div className="glass-panel p-6">
            <h3 className="font-bold text-lg text-gray-800 mb-4 flex items-center drop-shadow-sm">
              <Activity className="w-5 h-5 mr-2 text-orange-500" />
              Volumen de Citas
            </h3>
            <div className="h-[300px] w-full">
              {citas.length === 0 ? (
                <div className="h-full flex items-center justify-center text-gray-400">Sin datos en este rango</div>
              ) : (
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={citas} margin={{ top: 10, right: 30, left: 0, bottom: 0 }}>
                    <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#e2e8f0" />
                    <XAxis dataKey="mes" tick={{fill: '#64748b', fontSize: 12}} axisLine={false} tickLine={false} />
                    <YAxis tick={{fill: '#64748b', fontSize: 12}} axisLine={false} tickLine={false} />
                    <Tooltip contentStyle={{ borderRadius: '12px', border: 'none', boxShadow: '0 10px 15px -3px rgb(0 0 0 / 0.1)' }} />
                    <Legend wrapperStyle={{ paddingTop: '20px' }} />
                    <Line type="monotone" dataKey="Completada" stroke="#22c55e" strokeWidth={3} dot={{r: 4, strokeWidth: 2}} />
                    <Line type="monotone" dataKey="Programada" stroke="#eab308" strokeWidth={3} dot={{r: 4, strokeWidth: 2}} />
                    <Line type="monotone" dataKey="Cancelada" stroke="#ef4444" strokeWidth={3} dot={{r: 4, strokeWidth: 2}} />
                  </LineChart>
                </ResponsiveContainer>
              )}
            </div>
          </div>

          {/* Gráfico 4: Demografía (Pie) */}
          <div className="glass-panel p-6">
            <h3 className="font-bold text-lg text-gray-800 mb-4 flex items-center drop-shadow-sm">
              <Users className="w-5 h-5 mr-2 text-pink-500" />
              Distribución Demográfica de Pacientes
            </h3>
            <div className="h-[300px] w-full relative">
              {demografia.length === 0 ? (
                <div className="h-full flex items-center justify-center text-gray-400">No hay pacientes registrados</div>
              ) : (
                <ResponsiveContainer width="100%" height="100%">
                  <PieChart>
                    <Pie
                      data={demografia}
                      cx="50%"
                      cy="50%"
                      innerRadius={70}
                      outerRadius={100}
                      paddingAngle={5}
                      dataKey="value"
                    >
                      {demografia.map((entry, index) => (
                        <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                      ))}
                    </Pie>
                    <Tooltip contentStyle={{ borderRadius: '12px', border: 'none', boxShadow: '0 10px 15px -3px rgb(0 0 0 / 0.1)' }} />
                    <Legend verticalAlign="bottom" height={36} />
                  </PieChart>
                </ResponsiveContainer>
              )}
              {demografia.length > 0 && (
                <div className="absolute inset-0 flex items-center justify-center pointer-events-none -mt-8">
                  <div className="text-center">
                    <p className="text-3xl font-black text-clinical-blue">{demografia.reduce((a, b) => a + b.value, 0)}</p>
                    <p className="text-xs text-gray-500 font-bold uppercase tracking-wider">Total</p>
                  </div>
                </div>
              )}
            </div>
          </div>

        </div>
      )}
    </div>
  )
}
