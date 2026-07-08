import { useState, useEffect } from 'react'
import { useToast } from '../components/ui/ToastProvider'
import { TableSkeleton } from '../components/ui/Skeleton'
import api from '../api/axiosConfig'
import { Package, Plus, AlertTriangle, Trash2 } from 'lucide-react'
import { RoleGate } from '../components/RoleGate'
import PageHeader from '../components/ui/PageHeader'
import DataTable from '../components/ui/DataTable'
import Button from '../components/ui/Button'
import Modal from '../components/ui/Modal'
import Input from '../components/ui/Input'

export default function Inventario() {
  const toast = useToast();
  const [productos, setProductos] = useState([])
  const [loading, setLoading] = useState(true)
    
  const [showForm, setShowForm] = useState(false)
  const [newProducto, setNewProducto] = useState({ codigo: '', nombre: '', descripcion: '', precio: 0, stock: 0, stock_minimo: 5 })

  const fetchProductos = async () => {
    try {
      setLoading(true)
      const res = await api.get('/api/productos')
      setProductos(res.data)
    } catch (err) {
      toast.error("Error al cargar inventario")
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    fetchProductos()
  }, [])

  const handleCreateProducto = async (e) => {
    e.preventDefault()
    try {
      await api.post('/api/productos', newProducto)
      setNewProducto({ codigo: '', nombre: '', descripcion: '', precio: 0, stock: 0, stock_minimo: 5 })
      setShowForm(false)
      fetchProductos()
    } catch (err) {
      toast.error("Error al crear producto")
    }
  }

  const handleDeleteProducto = async (id) => {
    if(!window.confirm("¿Estás seguro de eliminar este insumo?")) return;
    try {
      await api.delete(`/api/productos/${id}`)
      fetchProductos()
    } catch(err) {
      toast.error("Error al eliminar producto.")
      setTimeout(() => toast.error(null), 3000)
    }
  }

  const columns = [
    { 
      header: 'Código', 
      accessor: 'codigo',
      render: (item) => <span className="font-mono text-cyan-400/70">{item.codigo}</span>
    },
    { 
      header: 'Producto', 
      accessor: 'nombre',
      render: (item) => (
        <div>
          <p className="font-bold text-white">{item.nombre}</p>
          {item.descripcion && <p className="text-xs text-slate-500">{item.descripcion}</p>}
        </div>
      )
    },
    { 
      header: 'Precio', 
      accessor: 'precio',
      render: (item) => <span className="font-medium text-slate-300">${item.precio.toFixed(2)}</span>
    },
    { 
      header: 'Stock Actual', 
      accessor: 'stock',
      render: (item) => {
        const isLowStock = item.stock <= item.stock_minimo
        return (
          <span className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-bold border ${isLowStock ? 'bg-red-500/10 text-red-400 border-red-500/20' : 'bg-green-500/10 text-green-400 border-green-500/20'}`}>
            <span className={`w-1.5 h-1.5 rounded-full mr-1.5 ${isLowStock ? 'bg-red-500' : 'bg-green-500'}`}></span>
            {item.stock} {isLowStock && '(¡Bajo!)'}
          </span>
        )
      }
    },
    { 
      header: 'Acciones', 
      accessor: 'acciones',
      render: (item) => (
        <RoleGate allowedRoles={['Administrador']}>
          <button onClick={() => handleDeleteProducto(item.id)} className="text-red-500 hover:text-red-400 bg-red-500/10 hover:bg-red-500/20 p-2 rounded-xl transition-colors" title="Eliminar Producto">
            <Trash2 className="w-4 h-4" />
          </button>
        </RoleGate>
      )
    }
  ]

  return (
    <div className="space-y-6 animate-fade-in-up">
      <PageHeader 
        title="Control de Inventario" 
        description="Gestión de farmacia e insumos clínicos"
        actions={
          <Button onClick={() => setShowForm(true)} variant="primary">
            <Plus className="w-4 h-4 mr-2" /> Nuevo Insumo
          </Button>
        }
      />

      
      <Modal isOpen={showForm} onClose={() => setShowForm(false)} title="Registrar Nuevo Insumo" maxWidth="max-w-2xl">
        <form onSubmit={handleCreateProducto} className="space-y-4">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <Input label="Código (Ej. MED-01)" required type="text" value={newProducto.codigo} onChange={e => setNewProducto({...newProducto, codigo: e.target.value})} />
            <Input label="Nombre del Producto" required type="text" value={newProducto.nombre} onChange={e => setNewProducto({...newProducto, nombre: e.target.value})} />
            
            <div className="md:col-span-2">
              <Input label="Descripción (Opcional)" type="text" value={newProducto.descripcion} onChange={e => setNewProducto({...newProducto, descripcion: e.target.value})} />
            </div>
            
            <Input label="Precio Unitario ($)" required type="number" step="0.01" value={newProducto.precio} onChange={e => setNewProducto({...newProducto, precio: parseFloat(e.target.value)})} />
            <Input label="Stock Inicial" required type="number" value={newProducto.stock} onChange={e => setNewProducto({...newProducto, stock: parseInt(e.target.value)})} />
            <Input label="Stock Mínimo (Alerta)" required type="number" value={newProducto.stock_minimo} onChange={e => setNewProducto({...newProducto, stock_minimo: parseInt(e.target.value)})} />
          </div>

          <div className="flex justify-end space-x-3 pt-4">
            <Button type="button" variant="ghost" onClick={() => setShowForm(false)}>Cancelar</Button>
            <Button type="submit" variant="primary">Guardar Producto</Button>
          </div>
        </form>
      </Modal>

      {loading ? (
        <TableSkeleton />
      ) : (
        <DataTable 
          columns={columns}
          data={productos}
          emptyMessage="Inventario vacío"
        />
      )}
    </div>
  )
}
