import { useState, useEffect } from 'react'
import api from '../api/axiosConfig'
import { ShoppingCart, Search, Plus, Minus, Trash2, Printer, User, Package } from 'lucide-react'
import { RoleGate } from '../components/RoleGate'
import jsPDF from 'jspdf'
import 'jspdf-autotable'

export default function Ventas() {
  const [clientes, setClientes] = useState([])
  const [productos, setProductos] = useState([])
  
  const [selectedCliente, setSelectedCliente] = useState('')
  const [metodoPago, setMetodoPago] = useState('Efectivo')
  const [carrito, setCarrito] = useState([])
  const [searchProd, setSearchProd] = useState('')
  
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)
  const [ventaExitosa, setVentaExitosa] = useState(null)

  useEffect(() => {
    const fetchData = async () => {
      try {
        const [cli, prod] = await Promise.all([
          api.get('/api/clientes'),
          api.get('/api/productos')
        ])
        setClientes(cli.data)
        setProductos(prod.data)
      } catch (err) {
        setError("Error al cargar datos.")
      }
    }
    fetchData()
  }, [])

  const filteredProductos = productos.filter(p => 
    (p.nombre.toLowerCase().includes(searchProd.toLowerCase()) || 
     p.codigo.toLowerCase().includes(searchProd.toLowerCase())) && p.stock > 0
  )

  const addToCart = (prod) => {
    const exists = carrito.find(item => item.producto_id === prod.id)
    if (exists) {
      if (exists.cantidad >= prod.stock) {
        setError(`Stock máximo de ${prod.nombre} alcanzado.`)
        setTimeout(() => setError(null), 3000)
        return
      }
      setCarrito(carrito.map(item => item.producto_id === prod.id ? { ...item, cantidad: item.cantidad + 1 } : item))
    } else {
      setCarrito([...carrito, { producto_id: prod.id, nombre: prod.nombre, precio_unitario: prod.precio, cantidad: 1, max_stock: prod.stock }])
    }
  }

  const updateCartQty = (id, delta) => {
    setCarrito(carrito.map(item => {
      if (item.producto_id === id) {
        const newQty = item.cantidad + delta
        if (newQty > 0 && newQty <= item.max_stock) return { ...item, cantidad: newQty }
      }
      return item
    }))
  }

  const removeFromCart = (id) => {
    setCarrito(carrito.filter(item => item.producto_id !== id))
  }

  const total = carrito.reduce((acc, item) => acc + (item.precio_unitario * item.cantidad), 0)

  const generatePDF = (ventaData, clienteNombre) => {
    const doc = new jsPDF()
    doc.setFontSize(18)
    doc.text("Clínica Veterinaria Sirbull", 14, 20)
    
    doc.setFontSize(12)
    doc.text("RECIBO DE VENTA", 14, 30)
    doc.setFontSize(10)
    doc.text(`Fecha: ${new Date().toLocaleString()}`, 14, 40)
    doc.text(`Cliente: ${clienteNombre}`, 14, 45)
    doc.text(`Método de Pago: ${metodoPago}`, 14, 50)
    
    const tableColumn = ["Producto", "Cant.", "Precio Unit.", "Subtotal"]
    const tableRows = []

    carrito.forEach(item => {
      const rowData = [
        item.nombre,
        item.cantidad.toString(),
        `$${item.precio_unitario.toFixed(2)}`,
        `$${(item.precio_unitario * item.cantidad).toFixed(2)}`
      ]
      tableRows.push(rowData)
    })

    doc.autoTable({
      head: [tableColumn],
      body: tableRows,
      startY: 55,
      theme: 'grid',
      headStyles: { fillColor: [37, 99, 235] }
    })

    const finalY = doc.lastAutoTable.finalY || 55
    doc.setFontSize(12)
    doc.setFont(undefined, 'bold')
    doc.text(`TOTAL: $${total.toFixed(2)}`, 14, finalY + 10)

    doc.save(`Recibo_Sirbull_${Date.now()}.pdf`)
  }

  const handleCheckout = async () => {
    if (!selectedCliente) {
      setError("Por favor seleccione un cliente.")
      return
    }
    if (carrito.length === 0) {
      setError("El carrito está vacío.")
      return
    }

    setLoading(true)
    try {
      const payload = {
        cliente_id: parseInt(selectedCliente),
        metodo_pago: metodoPago,
        detalles: carrito.map(c => ({
          producto_id: c.producto_id,
          cantidad: c.cantidad,
          precio_unitario: c.precio_unitario
        }))
      }
      
      const res = await api.post('/api/ventas', payload)
      
      const clienteInfo = clientes.find(c => c.id === parseInt(selectedCliente))
      generatePDF(res.data, clienteInfo ? clienteInfo.nombre : 'Consumidor Final')
      
      setVentaExitosa("¡Venta registrada exitosamente!")
      setCarrito([])
      setSelectedCliente('')
      
      const prodRes = await api.get('/api/productos')
      setProductos(prodRes.data)
      
      setTimeout(() => setVentaExitosa(null), 5000)
    } catch (err) {
      setError(err.response?.data?.detail || "Error al procesar la venta.")
      setTimeout(() => setError(null), 5000)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="space-y-6 relative z-10">
      <div className="flex justify-between items-center">
        <div>
          <h2 className="text-3xl font-bold text-gray-800 flex items-center">
            <ShoppingCart className="w-8 h-8 mr-3 text-clinical-blue drop-shadow-sm" />
            Punto de Venta
          </h2>
          <p className="text-gray-500 mt-1">Facturación y venta de productos</p>
        </div>
      </div>

      {error && <div className="bg-red-50 text-red-600 p-4 rounded-xl font-bold shadow-sm">{error}</div>}
      {ventaExitosa && <div className="bg-green-50 text-green-700 p-4 rounded-xl font-bold flex items-center shadow-sm"><Printer className="w-5 h-5 mr-2"/> {ventaExitosa} - El recibo PDF se ha descargado.</div>}

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        
        {/* Catálogo de Productos */}
        <div className="lg:col-span-2 glass-panel p-6 flex flex-col h-[70vh]">
          <div className="relative mb-4">
            <Search className="absolute left-3 top-2.5 h-5 w-5 text-gray-400" />
            <input 
              type="text"
              placeholder="Buscar producto por nombre o código..."
              value={searchProd}
              onChange={(e) => setSearchProd(e.target.value)}
              className="w-full pl-10 pr-4 py-2 input-3d"
            />
          </div>
          
          <div className="flex-1 overflow-y-auto grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4 pr-2">
            {filteredProductos.map(prod => (
              <div key={prod.id} onClick={() => addToCart(prod)} className="card-3d cursor-pointer flex flex-col justify-between p-4 group">
                <div>
                  <div className="text-xs text-clinical-blue font-mono mb-1">{prod.codigo}</div>
                  <h4 className="font-bold text-gray-800 leading-tight group-hover:text-clinical-accent transition-colors">{prod.nombre}</h4>
                </div>
                <div className="mt-4 flex justify-between items-end">
                  <span className="text-xs bg-gray-100 text-gray-600 px-2 py-1 rounded-full shadow-inner font-bold">Stock: {prod.stock}</span>
                  <span className="text-lg font-black text-clinical-blue">${prod.precio.toFixed(2)}</span>
                </div>
              </div>
            ))}
            {filteredProductos.length === 0 && (
              <div className="col-span-full flex flex-col items-center justify-center text-gray-400 py-12">
                <Package className="w-12 h-12 mb-2 text-gray-300 drop-shadow-sm" />
                <p>No se encontraron productos con stock.</p>
              </div>
            )}
          </div>
        </div>

        {/* Panel lateral: Carrito y Checkout */}
        <div className="lg:col-span-1 glass-panel p-6 flex flex-col h-[70vh]">
          <h3 className="font-bold text-lg border-b border-gray-200/50 pb-3 mb-4 flex items-center drop-shadow-sm">
            <User className="w-5 h-5 mr-2 text-clinical-blue" />
            Datos de Venta
          </h3>
          
          <div className="space-y-4 mb-6">
            <div>
              <label className="text-sm text-gray-600 mb-1 block">Cliente</label>
              <select 
                value={selectedCliente} 
                onChange={e => setSelectedCliente(e.target.value)}
                className="w-full input-3d"
              >
                <option value="">-- Seleccionar Cliente --</option>
                {clientes.map(c => <option key={c.id} value={c.id}>{c.nombre} ({c.dni})</option>)}
              </select>
            </div>
            
            <div>
              <label className="text-sm text-gray-600 mb-1 block">Método de Pago</label>
              <select 
                value={metodoPago} 
                onChange={e => setMetodoPago(e.target.value)}
                className="w-full input-3d"
              >
                <option value="Efectivo">Efectivo</option>
                <option value="Tarjeta">Tarjeta de Crédito / Débito</option>
                <option value="Transferencia">Transferencia</option>
              </select>
            </div>
          </div>

          <h3 className="font-bold text-lg border-b border-gray-200/50 pb-3 mb-4 drop-shadow-sm">Carrito</h3>
          <div className="flex-1 overflow-y-auto space-y-3 mb-4 pr-1">
            {carrito.length === 0 ? (
              <p className="text-gray-400 text-sm text-center mt-8">El carrito está vacío</p>
            ) : (
              carrito.map(item => (
                <div key={item.producto_id} className="flex justify-between items-center bg-white/50 p-2 rounded-xl border border-white shadow-sm hover:scale-[1.02] transition-transform">
                  <div className="flex-1">
                    <p className="font-bold text-sm text-gray-800 line-clamp-1">{item.nombre}</p>
                    <p className="text-xs text-clinical-blue font-bold">${item.precio_unitario.toFixed(2)}</p>
                  </div>
                  <div className="flex items-center space-x-2">
                    <button onClick={() => updateCartQty(item.producto_id, -1)} className="p-1 bg-gray-200 rounded-full text-gray-600 hover:bg-gray-300 shadow-inner"><Minus className="w-3 h-3" /></button>
                    <span className="text-sm font-bold w-4 text-center">{item.cantidad}</span>
                    <button onClick={() => updateCartQty(item.producto_id, 1)} className="p-1 bg-gray-200 rounded-full text-gray-600 hover:bg-gray-300 shadow-inner"><Plus className="w-3 h-3" /></button>
                    <button onClick={() => removeFromCart(item.producto_id)} className="p-1 text-red-500 hover:bg-red-100 rounded-full ml-1"><Trash2 className="w-4 h-4" /></button>
                  </div>
                </div>
              ))
            )}
          </div>
          
          <div className="border-t border-gray-200/50 pt-4">
            <div className="flex justify-between items-center mb-4">
              <span className="font-bold text-gray-600">Total:</span>
              <span className="text-3xl font-black text-clinical-blue drop-shadow-sm">${total.toFixed(2)}</span>
            </div>
            <RoleGate allowedRoles={['Administrador', 'Recepcionista']}>
              <button 
                onClick={handleCheckout}
                disabled={loading || carrito.length === 0}
                className={`w-full py-3 rounded-xl font-bold text-white flex justify-center items-center transition-all shadow-md ${loading || carrito.length === 0 ? 'bg-gray-400 cursor-not-allowed shadow-none' : 'bg-gradient-to-b from-green-500 to-green-600 hover:shadow-lg hover:-translate-y-0.5 active:translate-y-1'}`}
              >
                {loading ? 'Procesando...' : (
                  <>
                    <Printer className="w-5 h-5 mr-2 drop-shadow-sm" />
                    Cobrar e Imprimir
                  </>
                )}
              </button>
            </RoleGate>
          </div>
        </div>
      </div>
    </div>
  )
}
