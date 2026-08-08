import { useState, useEffect } from 'react'
import { useToast } from '../components/ui/ToastProvider'
import { TableSkeleton } from '../components/ui/Skeleton'
import api from '../api/axiosConfig'
import { ShoppingCart, Search, Plus, Minus, Trash2, Printer, User, Package, DollarSign } from 'lucide-react'
import { RoleGate } from '../components/RoleGate'
import PageHeader from '../components/ui/PageHeader'
import DataTable from '../components/ui/DataTable'
import Button from '../components/ui/Button'
import Modal from '../components/ui/Modal'
import Input from '../components/ui/Input'
import jsPDF from 'jspdf'
import 'jspdf-autotable'

export default function Ventas() {
  const toast = useToast();
  const [ventas, setVentas] = useState([])
  const [clientes, setClientes] = useState([])
  const [productos, setProductos] = useState([])
  
  const [showPOS, setShowPOS] = useState(false)
  const [selectedCliente, setSelectedCliente] = useState('')
  const [metodoPago, setMetodoPago] = useState('Efectivo')
  const [tipoComprobante, setTipoComprobante] = useState('Boleta')
  const [documentoFiscal, setDocumentoFiscal] = useState('')
  const [carrito, setCarrito] = useState([])
  const [searchProd, setSearchProd] = useState('')
  
  const [loading, setLoading] = useState(true)
    
  const fetchData = async () => {
    try {
      setLoading(true)
      const [ventasRes, cliRes, prodRes] = await Promise.all([
        api.get('/api/ventas'),
        api.get('/api/clientes'),
        api.get('/api/productos')
      ])
      setVentas(ventasRes.data)
      setClientes(cliRes.data)
      setProductos(prodRes.data)
    } catch (err) {
      toast.error("Error al cargar datos del sistema.")
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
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
        toast.error(`Stock máximo de ${prod.nombre} alcanzado.`)
        setTimeout(() => toast.error(null), 3000)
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
    doc.text(`Método de Pago: ${ventaData.metodo_pago}`, 14, 50)
    doc.text(`Comprobante: ${ventaData.tipo_comprobante}${ventaData.documento_fiscal ? ` (${ventaData.tipo_comprobante === 'Factura' ? 'RUC' : 'DNI'}: ${ventaData.documento_fiscal})` : ''}`, 14, 55)
    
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
      startY: 60,
      theme: 'grid',
      headStyles: { fillColor: [34, 211, 238] }
    })

    const finalY = doc.lastAutoTable.finalY || 60
    doc.setFontSize(12)
    doc.setFont(undefined, 'bold')
    doc.text(`TOTAL: $${ventaData.total.toFixed(2)}`, 14, finalY + 10)

    doc.save(`Recibo_Sirbull_${Date.now()}.pdf`)
  }

  const handleCheckout = async () => {
    if (!selectedCliente) {
      toast.error("Por favor seleccione un cliente.")
      return
    }
    if (carrito.length === 0) {
      toast.error("El carrito está vacío.")
      return
    }

    const doc = documentoFiscal.trim()
    if (tipoComprobante === 'Factura' && !/^\d{11}$/.test(doc)) {
      toast.error("Ingresa un RUC válido de 11 dígitos para emitir Factura.")
      return
    }
    if (tipoComprobante === 'Boleta' && !/^\d{8}$/.test(doc)) {
      toast.error("Ingresa un DNI válido de 8 dígitos para emitir Boleta.")
      return
    }

    try {
      const payload = {
        cliente_id: parseInt(selectedCliente),
        metodo_pago: metodoPago,
        tipo_comprobante: tipoComprobante,
        documento_fiscal: doc,
        detalles: carrito.map(c => ({
          producto_id: c.producto_id,
          cantidad: c.cantidad,
          precio_unitario: c.precio_unitario
        }))
      }
      
      const res = await api.post('/api/ventas', payload)
      
      const clienteInfo = clientes.find(c => c.id === parseInt(selectedCliente))
      generatePDF(res.data, clienteInfo ? clienteInfo.nombre : 'Consumidor Final')
      
      toast.success("¡Venta registrada exitosamente!")
      setCarrito([])
      setSelectedCliente('')
      setShowPOS(false)
      
      fetchData() // refresh all (ventas and stock)
      
      setTimeout(() => toast.success(null), 5000)
    } catch (err) {
      toast.error(err.response?.data?.detail || "Error al procesar la venta.")
      setTimeout(() => toast.error(null), 5000)
    }
  }

  const handleChangeEstado = async (ventaId, estado) => {
    try {
      await api.put(`/api/ventas/${ventaId}/estado`, null, { params: { estado } })
      toast.success(`Venta ${estado.toLowerCase()} correctamente.`)
      fetchData()
      setTimeout(() => toast.success(null), 4000)
    } catch (err) {
      toast.error(err.response?.data?.detail || "Error al actualizar el estado de la venta.")
      setTimeout(() => toast.error(null), 4000)
    }
  }

  const ventaBadgeClass = (estado) => {
    const styles = {
      'Pendiente': 'bg-amber-50 text-amber-700 border-amber-200',
      'Confirmada': 'bg-emerald-50 text-emerald-700 border-emerald-200',
      'Entregada': 'bg-emerald-50 text-emerald-700 border-emerald-200',
      'Cancelada': 'bg-slate-100 text-slate-600 border-slate-200',
    }
    return `px-2 py-0.5 rounded-full text-xs font-bold border ${styles[estado] || styles['Pendiente']}`
  }

  const columns = [
    {
      header: 'ID / Fecha',
      accessor: 'fecha',
      render: (item) => {
        const date = new Date(item.fecha)
        return (
          <div>
            <p className="font-bold text-slate-900 flex items-center">
              <ShoppingCart className="w-4 h-4 mr-2 text-indigo-600" />
              VNT-{String(item.id).padStart(4, '0')}
            </p>
            <p className="text-xs text-slate-500 mt-1">{date.toLocaleString()}</p>
          </div>
        )
      }
    },
    {
      header: 'Cliente',
      accessor: 'cliente_id',
      render: (item) => {
        const clienteInfo = clientes.find(c => c.id === item.cliente_id)
        return <span className="font-medium text-slate-600">{clienteInfo ? clienteInfo.nombre : `ID: ${item.cliente_id}`}</span>
      }
    },
    {
      header: 'Comprobante',
      accessor: 'tipo_comprobante',
      render: (item) => (
        <div>
          <p className="text-slate-600">{item.tipo_comprobante}</p>
          {item.documento_fiscal && (
            <p className="text-xs text-slate-400">{item.tipo_comprobante === 'Factura' ? 'RUC' : 'DNI'}: {item.documento_fiscal}</p>
          )}
        </div>
      )
    },
    {
      header: 'Código de Recojo',
      accessor: 'codigo_recojo',
      render: (item) => (
        <span className="font-mono font-bold text-indigo-600 text-sm">{item.codigo_recojo || '—'}</span>
      )
    },
    {
      header: 'Total',
      accessor: 'total',
      render: (item) => <span className="font-bold text-indigo-600">${item.total.toFixed(2)}</span>
    },
    {
      header: 'Pago',
      accessor: 'metodo_pago',
      render: (item) => <span className="text-slate-600 text-sm">{item.metodo_pago}</span>
    },
    {
      header: 'Estado',
      accessor: 'estado',
      render: (item) => <span className={`inline-block ${ventaBadgeClass(item.estado)}`}>{item.estado}</span>
    },
    {
      header: 'Acciones',
      accessor: 'acciones',
      render: (item) => (
        <div className="flex items-center space-x-2">
          {item.estado === 'Pendiente' && (
            <Button variant="primary" size="sm" onClick={() => handleChangeEstado(item.id, 'Confirmada')}>
              Confirmar
            </Button>
          )}
          {item.estado === 'Confirmada' && (
            <Button variant="secondary" size="sm" onClick={() => handleChangeEstado(item.id, 'Entregada')}>
              Entregar
            </Button>
          )}
          {(item.estado === 'Pendiente' || item.estado === 'Confirmada') && (
            <Button variant="danger" size="sm" onClick={() => handleChangeEstado(item.id, 'Cancelada')}>
              Cancelar
            </Button>
          )}
          {item.estado === 'Entregada' || item.estado === 'Cancelada' ? (
            <span className="text-slate-400 text-xs">—</span>
          ) : null}
        </div>
      )
    }
  ]

  return (
    <div className="space-y-6 animate-fade-in-up">
      <PageHeader 
        title="Historial de Ventas" 
        description="Listado de transacciones y facturación"
        actions={
          <RoleGate allowedRoles={['Administrador', 'Recepcionista']}>
            <Button onClick={() => setShowPOS(true)} variant="primary">
              <Plus className="w-4 h-4 mr-2" /> Nueva Venta
            </Button>
          </RoleGate>
        }
      />

            
      {loading ? (
        <TableSkeleton />
      ) : (
        <DataTable 
          columns={columns}
          data={ventas}
          emptyMessage="No hay ventas registradas."
        />
      )}

      {/* POS Modal */}
      <Modal isOpen={showPOS} onClose={() => setShowPOS(false)} title="Punto de Venta" maxWidth="max-w-6xl">
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          
          {/* Catálogo de Productos */}
          <div className="lg:col-span-2 flex flex-col h-[60vh]">
            <div className="relative mb-4">
              <Search className="absolute left-3 top-2.5 h-5 w-5 text-slate-400" />
              <input 
                type="text"
                placeholder="Buscar producto por nombre o código..."
                value={searchProd}
                onChange={(e) => setSearchProd(e.target.value)}
                className="w-full pl-10 pr-4 py-2 bg-white border border-slate-200 rounded-xl text-slate-900 focus:ring-1 focus:ring-indigo-500 outline-none"
              />
            </div>
            
            <div className="flex-1 overflow-y-auto grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4 pr-2">
              {filteredProductos.map(prod => (
                <div key={prod.id} onClick={() => addToCart(prod)} className="bg-white border border-slate-100 rounded-xl cursor-pointer flex flex-col justify-between p-4 group hover:border-indigo-300 transition-colors">
                  <div>
                    <div className="text-xs text-indigo-600 font-mono mb-1">{prod.codigo}</div>
                    <h4 className="font-bold text-slate-900 leading-tight group-hover:text-indigo-600 transition-colors">{prod.nombre}</h4>
                  </div>
                  <div className="mt-4 flex justify-between items-end">
                    <span className="text-xs bg-indigo-50 text-indigo-600 px-2 py-1 rounded-md font-bold">Stock: {prod.stock}</span>
                    <span className="text-lg font-black text-slate-900">${prod.precio.toFixed(2)}</span>
                  </div>
                </div>
              ))}
              {filteredProductos.length === 0 && (
                <div className="col-span-full flex flex-col items-center justify-center text-slate-500 py-12">
                  <Package className="w-12 h-12 mb-2 opacity-50" />
                  <p>No se encontraron productos con stock.</p>
                </div>
              )}
            </div>
          </div>

          {/* Panel lateral: Carrito y Checkout */}
          <div className="lg:col-span-1 flex flex-col h-[60vh] bg-white p-4 rounded-xl border border-slate-100">
            <h3 className="font-bold text-lg border-b border-slate-200 pb-3 mb-4 flex items-center text-slate-900">
              <User className="w-5 h-5 mr-2 text-indigo-600" />
              Datos de Venta
            </h3>
            
            <div className="space-y-4 mb-6">
              <div>
                <label className="text-xs font-bold text-slate-400 uppercase tracking-widest mb-1 block">Cliente</label>
                <select 
                  value={selectedCliente} 
                  onChange={e => setSelectedCliente(e.target.value)}
                  className="w-full bg-white border border-slate-200 rounded-xl px-4 py-2 text-slate-900 focus:ring-1 focus:ring-indigo-500 outline-none"
                >
                  <option value="" className="bg-white">-- Seleccionar Cliente --</option>
                  {clientes.map(c => <option key={c.id} value={c.id} className="bg-white">{c.nombre} ({c.dni})</option>)}
                </select>
              </div>
              
              <div>
                <label className="text-xs font-bold text-slate-400 uppercase tracking-widest mb-1 block">Tipo de Comprobante</label>
                <select 
                  value={tipoComprobante} 
                  onChange={e => setTipoComprobante(e.target.value)}
                  className="w-full bg-white border border-slate-200 rounded-xl px-4 py-2 text-slate-900 focus:ring-1 focus:ring-indigo-500 outline-none"
                >
                  <option value="Boleta" className="bg-white">Boleta</option>
                  <option value="Factura" className="bg-white">Factura</option>
                </select>
              </div>

              <div>
                <label className="text-xs font-bold text-slate-400 uppercase tracking-widest mb-1 block">
                  {tipoComprobante === 'Factura' ? 'RUC para Factura' : 'DNI para Boleta'}
                </label>
                <input
                  type="text"
                  inputMode="numeric"
                  maxLength={tipoComprobante === 'Factura' ? 11 : 8}
                  value={documentoFiscal}
                  onChange={e => setDocumentoFiscal(e.target.value.replace(/\D/g, ''))}
                  placeholder={tipoComprobante === 'Factura' ? 'RUC (11 dígitos)' : 'DNI (8 dígitos)'}
                  className="w-full bg-white border border-slate-200 rounded-xl px-4 py-2 text-slate-900 focus:ring-1 focus:ring-indigo-500 outline-none"
                />
              </div>

              <div>
                <label className="text-xs font-bold text-slate-400 uppercase tracking-widest mb-1 block">Método de Pago</label>
                <select 
                  value={metodoPago} 
                  onChange={e => setMetodoPago(e.target.value)}
                  className="w-full bg-white border border-slate-200 rounded-xl px-4 py-2 text-slate-900 focus:ring-1 focus:ring-indigo-500 outline-none"
                >
                  <option value="Efectivo" className="bg-white">Efectivo</option>
                  <option value="Tarjeta" className="bg-white">Tarjeta de Crédito / Débito</option>
                  <option value="Transferencia" className="bg-white">Transferencia</option>
                </select>
              </div>
            </div>

            <h3 className="font-bold text-lg border-b border-slate-200 pb-3 mb-4 text-slate-900">Carrito</h3>
            <div className="flex-1 overflow-y-auto space-y-3 mb-4 pr-1">
              {carrito.length === 0 ? (
                <p className="text-slate-500 text-sm text-center mt-8 italic">El carrito está vacío</p>
              ) : (
                carrito.map(item => (
                  <div key={item.producto_id} className="flex justify-between items-center bg-slate-50 p-3 rounded-xl border border-slate-100">
                    <div className="flex-1">
                      <p className="font-bold text-sm text-slate-900 line-clamp-1">{item.nombre}</p>
                      <p className="text-xs text-indigo-600 font-bold">${item.precio_unitario.toFixed(2)}</p>
                    </div>
                    <div className="flex items-center space-x-2">
                      <button onClick={() => updateCartQty(item.producto_id, -1)} className="p-1 bg-slate-100 rounded-lg text-slate-900 hover:bg-slate-100"><Minus className="w-3 h-3" /></button>
                      <span className="text-sm font-bold w-4 text-center text-slate-900">{item.cantidad}</span>
                      <button onClick={() => updateCartQty(item.producto_id, 1)} className="p-1 bg-slate-100 rounded-lg text-slate-900 hover:bg-slate-100"><Plus className="w-3 h-3" /></button>
                      <button onClick={() => removeFromCart(item.producto_id)} className="p-1 text-rose-600 hover:bg-rose-100 rounded-lg ml-1"><Trash2 className="w-4 h-4" /></button>
                    </div>
                  </div>
                ))
              )}
            </div>
            
            <div className="border-t border-slate-200 pt-4">
              <div className="flex justify-between items-center mb-4">
                <span className="font-bold text-slate-400">Total:</span>
                <span className="text-3xl font-black text-indigo-600">${total.toFixed(2)}</span>
              </div>
              <Button 
                onClick={handleCheckout}
                disabled={carrito.length === 0}
                variant="primary"
                className="w-full flex justify-center py-4"
              >
                <DollarSign className="w-5 h-5 mr-2" />
                Cobrar e Imprimir
              </Button>
            </div>
          </div>
        </div>
      </Modal>
    </div>
  )
}
