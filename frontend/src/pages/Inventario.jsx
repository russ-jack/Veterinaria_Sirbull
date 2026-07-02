import { useState, useEffect } from 'react'
import api from '../api/axiosConfig'
import { Package, Plus, AlertTriangle, ArrowDownToLine, ArrowUpToLine, Trash2 } from 'lucide-react'
import { RoleGate } from '../components/RoleGate'

export default function Inventario() {
  const [productos, setProductos] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)
  
  const [showForm, setShowForm] = useState(false)
  const [newProducto, setNewProducto] = useState({ codigo: '', nombre: '', descripcion: '', precio: 0, stock: 0, stock_minimo: 5 })

  const fetchProductos = async () => {
    try {
      setLoading(true)
      const res = await api.get('/api/productos')
      setProductos(res.data)
    } catch (err) {
      setError("Error al cargar inventario")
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
      setError("Error al crear producto")
    }
  }

  const handleStockUpdate = async (id, cantidad, operacion) => {
    try {
      await api.put(`/api/productos/${id}/stock?cantidad=${cantidad}&operacion=${operacion}`)
      fetchProductos()
    } catch (err) {
      setError(err.response?.data?.detail || "Error al actualizar stock")
      setTimeout(() => setError(null), 3000)
    }
  }

  const handleDeleteProducto = async (id) => {
    if(!window.confirm("¿Estás seguro de eliminar este insumo?")) return;
    try {
      await api.delete(`/api/productos/${id}`)
      fetchProductos()
    } catch(err) {
      setError("Error al eliminar producto.")
      setTimeout(() => setError(null), 3000)
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex justify-between items-center z-10 relative">
        <div>
          <h2 className="text-3xl font-bold text-gray-800 flex items-center">
            <Package className="w-8 h-8 mr-3 text-clinical-blue drop-shadow-sm" />
            Control de Inventario
          </h2>
          <p className="text-gray-500 mt-1">Gestión de farmacia e insumos clínicos</p>
        </div>
        <button 
          onClick={() => setShowForm(!showForm)}
          className="btn-3d flex items-center"
        >
          <Plus className="w-5 h-5 mr-2" />
          Nuevo Producto
        </button>
      </div>

      {error && (
        <div className="bg-red-50 text-red-600 p-4 rounded-lg flex items-center border border-red-100">
          <AlertTriangle className="w-5 h-5 mr-2" />
          {error}
        </div>
      )}

      {showForm && (
        <div className="glass-panel p-6 z-10 relative">
          <h3 className="text-lg font-bold text-gray-800 mb-4 drop-shadow-sm">Registrar Nuevo Insumo</h3>
          <form onSubmit={handleCreateProducto} className="grid grid-cols-1 md:grid-cols-4 gap-4">
            <input type="text" placeholder="Código (Ej. MED-01)" required value={newProducto.codigo} onChange={e => setNewProducto({...newProducto, codigo: e.target.value})} className="input-3d" />
            <input type="text" placeholder="Nombre del Producto" required value={newProducto.nombre} onChange={e => setNewProducto({...newProducto, nombre: e.target.value})} className="input-3d md:col-span-2" />
            <input type="text" placeholder="Descripción (Opcional)" value={newProducto.descripcion} onChange={e => setNewProducto({...newProducto, descripcion: e.target.value})} className="input-3d" />
            
            <div className="flex flex-col">
              <label className="text-xs text-gray-500 mb-1">Precio Unitario ($)</label>
              <input type="number" step="0.01" required value={newProducto.precio} onChange={e => setNewProducto({...newProducto, precio: parseFloat(e.target.value)})} className="input-3d" />
            </div>
            <div className="flex flex-col">
              <label className="text-xs text-gray-500 mb-1">Stock Inicial</label>
              <input type="number" required value={newProducto.stock} onChange={e => setNewProducto({...newProducto, stock: parseInt(e.target.value)})} className="input-3d" />
            </div>
            <div className="flex flex-col">
              <label className="text-xs text-gray-500 mb-1">Stock Mínimo (Alerta)</label>
              <input type="number" required value={newProducto.stock_minimo} onChange={e => setNewProducto({...newProducto, stock_minimo: parseInt(e.target.value)})} className="input-3d" />
            </div>

            <div className="md:col-span-4 flex justify-end space-x-2 mt-2">
              <button type="button" onClick={() => setShowForm(false)} className="px-4 py-2 text-gray-500 font-medium hover:text-gray-700">Cancelar</button>
              <button type="submit" className="btn-3d">Guardar Producto</button>
            </div>
          </form>
        </div>
      )}

      {loading ? (
        <div className="flex justify-center p-12"><div className="animate-spin rounded-full h-12 w-12 border-b-2 border-clinical-blue"></div></div>
      ) : productos.length === 0 ? (
        <div className="glass-panel p-12 text-center text-gray-500">
          <Package className="w-12 h-12 mx-auto mb-3 text-gray-300" />
          <p className="text-lg font-medium">Inventario vacío.</p>
        </div>
      ) : (
        <div className="glass-panel overflow-hidden z-0 relative">
          <table className="w-full text-left">
            <thead className="bg-gray-50/50 text-gray-600 text-sm uppercase tracking-wider">
              <tr>
                <th className="p-4">Código</th>
                <th className="p-4">Producto</th>
                <th className="p-4">Precio</th>
                <th className="p-4">Stock Actual</th>
                <th className="p-4">Acciones</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-100/50 text-sm relative">
              {productos.map((prod) => {
                const isLowStock = prod.stock <= prod.stock_minimo;
                return (
                  <tr key={prod.id} className={`table-row-3d ${isLowStock ? 'bg-red-50/50 hover:bg-red-50' : ''}`}>
                    <td className="p-4 font-mono text-gray-500">{prod.codigo}</td>
                    <td className="p-4">
                      <p className="font-bold text-gray-800">{prod.nombre}</p>
                      {prod.descripcion && <p className="text-xs text-gray-500">{prod.descripcion}</p>}
                    </td>
                    <td className="p-4 font-medium text-gray-700">${prod.precio.toFixed(2)}</td>
                    <td className="p-4">
                      <div className="flex items-center">
                        <span className={`px-3 py-1 rounded-full text-xs font-bold shadow-sm ${isLowStock ? 'bg-red-500 text-white drop-shadow-md' : 'bg-green-100 text-green-800'}`}>
                          {prod.stock} {isLowStock && '(¡Bajo!)'}
                        </span>
                        <RoleGate allowedRoles={['Administrador']}>
                          <button onClick={() => handleDeleteProducto(prod.id)} className="bg-gray-200 text-gray-500 hover:bg-red-100 hover:text-red-700 p-1.5 rounded ml-2" title="Eliminar Producto">
                            <Trash2 className="w-4 h-4" />
                          </button>
                        </RoleGate>
                      </div>
                    </td>
                  </tr>
                )
              })}
            </tbody>
          </table>
        </div>
      )}
    </div>
  )
}
