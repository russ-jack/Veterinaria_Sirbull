import { useState, useEffect } from 'react'
import { useToast } from '../components/ui/ToastProvider'
import { TableSkeleton } from '../components/ui/Skeleton'
import api from '../api/axiosConfig'
import { Package, Plus, AlertTriangle, Trash2, Pencil, Truck, FileInput, PlusCircle, MinusCircle, Eye } from 'lucide-react'
import { RoleGate } from '../components/RoleGate'
import PageHeader from '../components/ui/PageHeader'
import DataTable from '../components/ui/DataTable'
import Button from '../components/ui/Button'
import Modal from '../components/ui/Modal'
import Input from '../components/ui/Input'

const TAB_PRODUCTOS = 'productos'
const TAB_PROVEEDORES = 'proveedores'
const TAB_INGRESOS = 'ingresos'

const selectCls = "w-full bg-white border border-slate-200 rounded-xl px-4 py-3 text-slate-900 focus:ring-1 focus:ring-indigo-500 outline-none transition-all"

export default function Inventario() {
  const toast = useToast();
  const [tab, setTab] = useState(TAB_PRODUCTOS)

  const [productos, setProductos] = useState([])
  const [proveedores, setProveedores] = useState([])
  const [ingresos, setIngresos] = useState([])
  const [loading, setLoading] = useState(true)

  const [showProductoForm, setShowProductoForm] = useState(false)
  const [editingProducto, setEditingProducto] = useState(null)
  const [productoForm, setProductoForm] = useState({ codigo: '', codigo_barra: '', nombre: '', descripcion: '', precio: 0, stock: 0, stock_minimo: 5, proveedor_id: '', imagen: '' })

  const [showProveedorForm, setShowProveedorForm] = useState(false)
  const [editingProveedor, setEditingProveedor] = useState(null)
  const [proveedorForm, setProveedorForm] = useState({ ruc: '', nombre: '', telefono: '', direccion: '', email: '' })

  const [showIngresoForm, setShowIngresoForm] = useState(false)
  const [ingresoForm, setIngresoForm] = useState({ proveedor_id: '', tipo_pago: 'Contado', numero_factura: '' })
  const [ingresoItems, setIngresoItems] = useState([{ producto_id: '', cantidad: 1, precio_unitario: 0 }])
  const [ingresoDetail, setIngresoDetail] = useState(null)

  const fetchProductos = async () => {
    const res = await api.get('/api/productos')
    setProductos(res.data)
  }

  const fetchProveedores = async () => {
    const res = await api.get('/api/proveedores')
    setProveedores(res.data)
  }

  const fetchIngresos = async () => {
    const res = await api.get('/api/ingresos')
    setIngresos(res.data)
  }

  const fetchAll = async () => {
    try {
      setLoading(true)
      await Promise.all([fetchProductos(), fetchProveedores(), fetchIngresos()])
    } catch (err) {
      toast.error("Error al cargar datos del inventario")
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    fetchAll()
  }, [])

  const resetProductoForm = () => {
    setProductoForm({ codigo: '', codigo_barra: '', nombre: '', descripcion: '', precio: 0, stock: 0, stock_minimo: 5, proveedor_id: '', imagen: '' })
    setEditingProducto(null)
  }

  const openNewProducto = () => {
    resetProductoForm()
    setShowProductoForm(true)
  }

  const openEditProducto = (item) => {
    setEditingProducto(item)
    setProductoForm({
      codigo: item.codigo,
      codigo_barra: item.codigo_barra || '',
      nombre: item.nombre,
      descripcion: item.descripcion || '',
      precio: item.precio,
      stock: item.stock,
      stock_minimo: item.stock_minimo,
      proveedor_id: item.proveedor_id || '',
      imagen: item.imagen || ''
    })
    setShowProductoForm(true)
  }

  const handleSaveProducto = async (e) => {
    e.preventDefault()
    const payload = {
      ...productoForm,
      precio: parseFloat(productoForm.precio),
      stock: parseInt(productoForm.stock),
      stock_minimo: parseInt(productoForm.stock_minimo),
      proveedor_id: productoForm.proveedor_id ? parseInt(productoForm.proveedor_id) : null
    }
    try {
      if (editingProducto) {
        await api.put(`/api/productos/${editingProducto.id}`, payload)
      } else {
        await api.post('/api/productos', payload)
      }
      setShowProductoForm(false)
      resetProductoForm()
      fetchProductos()
      toast.success(editingProducto ? "Producto actualizado" : "Producto creado")
    } catch (err) {
      toast.error(editingProducto ? "Error al actualizar producto" : "Error al crear producto")
    }
  }

  const handleDeleteProducto = async (id) => {
    if (!window.confirm("¿Estás seguro de eliminar este insumo?")) return;
    try {
      await api.delete(`/api/productos/${id}`)
      fetchProductos()
      toast.success("Producto eliminado")
    } catch (err) {
      toast.error("Error al eliminar producto.")
    }
  }

  const handleImagenFile = (e) => {
    const file = e.target.files?.[0]
    if (!file) return
    if (!file.type.startsWith('image/')) { toast.error("El archivo debe ser una imagen"); return; }
    if (file.size > 1.5 * 1024 * 1024) { toast.error("La imagen no debe superar 1.5 MB"); return; }
    const reader = new FileReader()
    reader.onload = () => setProductoForm(f => ({ ...f, imagen: reader.result }))
    reader.onerror = () => toast.error("No se pudo leer la imagen")
    reader.readAsDataURL(file)
  }

  const resetProveedorForm = () => {
    setProveedorForm({ ruc: '', nombre: '', telefono: '', direccion: '', email: '' })
    setEditingProveedor(null)
  }

  const openNewProveedor = () => {
    resetProveedorForm()
    setShowProveedorForm(true)
  }

  const openEditProveedor = (item) => {
    setEditingProveedor(item)
    setProveedorForm({
      ruc: item.ruc,
      nombre: item.nombre,
      telefono: item.telefono || '',
      direccion: item.direccion || '',
      email: item.email || ''
    })
    setShowProveedorForm(true)
  }

  const handleSaveProveedor = async (e) => {
    e.preventDefault()
    try {
      if (editingProveedor) {
        await api.put(`/api/proveedores/${editingProveedor.id}`, proveedorForm)
      } else {
        await api.post('/api/proveedores', proveedorForm)
      }
      setShowProveedorForm(false)
      resetProveedorForm()
      fetchProveedores()
      toast.success(editingProveedor ? "Proveedor actualizado" : "Proveedor creado")
    } catch (err) {
      toast.error(editingProveedor ? "Error al actualizar proveedor" : "Error al crear proveedor")
    }
  }

  const handleDeleteProveedor = async (id) => {
    if (!window.confirm("¿Estás seguro de eliminar este proveedor?")) return;
    try {
      await api.delete(`/api/proveedores/${id}`)
      fetchProveedores()
      toast.success("Proveedor eliminado")
    } catch (err) {
      toast.error("Error al eliminar proveedor.")
    }
  }

  const handleDeleteIngreso = async (item) => {
    if (!window.confirm(`¿Eliminar el ingreso de ${item.proveedor_nombre} por $${item.total.toFixed(2)}? El stock de los productos se revertirá.`)) return;
    try {
      await api.delete(`/api/ingresos/${item.id}`)
      setIngresoDetail(null)
      await Promise.all([fetchIngresos(), fetchProductos()])
      toast.success("Ingreso eliminado y stock revertido")
    } catch (err) {
      toast.error(err.response?.data?.detail || "Error al eliminar ingreso.")
    }
  }

  const ingresoTotal = ingresoItems.reduce((acc, it) => acc + ((parseFloat(it.precio_unitario) || 0) * (parseInt(it.cantidad) || 0)), 0)

  const updateIngresoItem = (index, key, value) => {
    setIngresoItems(items => items.map((it, i) => i === index ? { ...it, [key]: value } : it))
  }

  const addIngresoItem = () => setIngresoItems(items => [...items, { producto_id: '', cantidad: 1, precio_unitario: 0 }])
  const removeIngresoItem = (index) => setIngresoItems(items => items.filter((_, i) => i !== index))

  const handleSaveIngreso = async (e) => {
    e.preventDefault()
    if (!ingresoForm.proveedor_id) { toast.error("Selecciona un proveedor"); return; }
    const detalles = ingresoItems
      .filter(it => it.producto_id && parseInt(it.cantidad) > 0)
      .map(it => ({ producto_id: parseInt(it.producto_id), cantidad: parseInt(it.cantidad), precio_unitario: parseFloat(it.precio_unitario) || 0 }))
    if (detalles.length === 0) { toast.error("Agrega al menos un producto con cantidad"); return; }
    try {
      await api.post('/api/ingresos', {
        proveedor_id: parseInt(ingresoForm.proveedor_id),
        tipo_pago: ingresoForm.tipo_pago,
        numero_factura: ingresoForm.numero_factura || null,
        detalles
      })
      setShowIngresoForm(false)
      setIngresoForm({ proveedor_id: '', tipo_pago: 'Contado', numero_factura: '' })
      setIngresoItems([{ producto_id: '', cantidad: 1, precio_unitario: 0 }])
      await Promise.all([fetchIngresos(), fetchProductos()])
      toast.success("Ingreso de mercadería registrado")
    } catch (err) {
      toast.error(err.response?.data?.detail || "Error al registrar ingreso")
    }
  }

  const irATab = (tabKey) => {
    setShowIngresoForm(false)
    setTab(tabKey)
  }

  const stockBadge = (item) => {
    const isLowStock = item.stock <= item.stock_minimo
    return (
      <span className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-bold border ${isLowStock ? 'bg-rose-50 text-rose-600 border-rose-200' : 'bg-emerald-50 text-emerald-600 border-emerald-200'}`}>
        <span className={`w-1.5 h-1.5 rounded-full mr-1.5 ${isLowStock ? 'bg-rose-500' : 'bg-emerald-500'}`}></span>
        {item.stock} {isLowStock && '(¡Bajo!)'}
      </span>
    )
  }

  const productoColumns = [
    { header: 'Foto', accessor: 'imagen', render: (item) => (
        item.imagen
          ? <img src={item.imagen} alt={item.nombre} className="w-10 h-10 rounded-lg object-contain border border-slate-100 bg-white" />
          : <div className="w-10 h-10 rounded-lg bg-slate-50 border border-slate-100 flex items-center justify-center text-slate-300"><Package className="w-5 h-5" /></div>
      )
    },
    { header: 'Código', accessor: 'codigo', render: (item) => <span className="font-mono text-indigo-600/70">{item.codigo}</span> },
    { header: 'Cód. Barras / EAN', accessor: 'codigo_barra', render: (item) => <span className="font-mono text-slate-500">{item.codigo_barra || '—'}</span> },
    { header: 'Producto', accessor: 'nombre', render: (item) => (
        <div>
          <p className="font-bold text-slate-900">{item.nombre}</p>
          {item.descripcion && <p className="text-xs text-slate-500">{item.descripcion}</p>}
        </div>
      )
    },
    { header: 'Proveedor', accessor: 'proveedor_nombre', render: (item) => <span className="text-slate-400">{item.proveedor_nombre || '—'}</span> },
    { header: 'Precio', accessor: 'precio', render: (item) => <span className="font-medium text-slate-600">${item.precio.toFixed(2)}</span> },
    { header: 'Stock Mín.', accessor: 'stock_minimo', render: (item) => <span className="text-slate-500">{item.stock_minimo}</span> },
    { header: 'Stock Actual', accessor: 'stock', render: stockBadge },
    { header: 'Acciones', accessor: 'acciones', render: (item) => (
        <RoleGate allowedRoles={['Administrador']}>
          <div className="flex items-center space-x-2">
            <button onClick={() => openEditProducto(item)} className="text-indigo-600 hover:text-indigo-500 bg-indigo-50 hover:bg-indigo-100 p-2 rounded-xl transition-colors" title="Editar Producto">
              <Pencil className="w-4 h-4" />
            </button>
            <button onClick={() => handleDeleteProducto(item.id)} className="text-rose-600 hover:text-rose-600 bg-rose-50 hover:bg-rose-100 p-2 rounded-xl transition-colors" title="Eliminar Producto">
              <Trash2 className="w-4 h-4" />
            </button>
          </div>
        </RoleGate>
      )
    }
  ]

  const proveedorColumns = [
    { header: 'RUC', accessor: 'ruc', render: (item) => <span className="font-mono text-indigo-600/70">{item.ruc}</span> },
    { header: 'Nombre', accessor: 'nombre', render: (item) => <span className="font-bold text-slate-900">{item.nombre}</span> },
    { header: 'Teléfono', accessor: 'telefono', render: (item) => <span className="text-slate-400">{item.telefono || '—'}</span> },
    { header: 'Email', accessor: 'email', render: (item) => <span className="text-slate-400">{item.email || '—'}</span> },
    { header: 'Dirección', accessor: 'direccion', render: (item) => <span className="text-slate-400">{item.direccion || '—'}</span> },
    { header: 'Acciones', accessor: 'acciones', render: (item) => (
        <RoleGate allowedRoles={['Administrador']}>
          <div className="flex items-center space-x-2">
            <button onClick={() => openEditProveedor(item)} className="text-indigo-600 hover:text-indigo-500 bg-indigo-50 hover:bg-indigo-100 p-2 rounded-xl transition-colors" title="Editar Proveedor">
              <Pencil className="w-4 h-4" />
            </button>
            <button onClick={() => handleDeleteProveedor(item.id)} className="text-rose-600 hover:text-rose-600 bg-rose-50 hover:bg-rose-100 p-2 rounded-xl transition-colors" title="Eliminar Proveedor">
              <Trash2 className="w-4 h-4" />
            </button>
          </div>
        </RoleGate>
      )
    }
  ]

  const ingresoColumns = [
    { header: 'Fecha', accessor: 'fecha', render: (item) => <span className="text-slate-600">{new Date(item.fecha).toLocaleString('es-ES')}</span> },
    { header: 'Proveedor', accessor: 'proveedor_nombre', render: (item) => <span className="font-bold text-indigo-600">{item.proveedor_nombre}</span> },
    { header: 'Tipo de Pago', accessor: 'tipo_pago', render: (item) => <span className="text-slate-400">{item.tipo_pago}</span> },
    { header: 'Nº Factura', accessor: 'numero_factura', render: (item) => <span className="font-mono text-slate-400">{item.numero_factura || '—'}</span> },
    { header: 'Items', accessor: 'detalles', render: (item) => <span className="text-slate-400">{item.detalles?.length ?? 0}</span> },
    { header: 'Total', accessor: 'total', render: (item) => <span className="font-bold text-slate-900">${item.total.toFixed(2)}</span> },
    { header: 'Acciones', accessor: 'acciones', render: (item) => (
        <div className="flex items-center space-x-2">
          <button onClick={() => setIngresoDetail(item)} className="text-indigo-600 hover:text-indigo-500 bg-indigo-50 hover:bg-indigo-100 p-2 rounded-xl transition-colors" title="Ver Detalle">
            <Eye className="w-4 h-4" />
          </button>
          <RoleGate allowedRoles={['Administrador']}>
            <button onClick={() => handleDeleteIngreso(item)} className="text-rose-600 hover:text-rose-600 bg-rose-50 hover:bg-rose-100 p-2 rounded-xl transition-colors" title="Eliminar Ingreso">
              <Trash2 className="w-4 h-4" />
            </button>
          </RoleGate>
        </div>
      )
    },
  ]

  const tabs = [
    { key: TAB_PRODUCTOS, label: 'Productos', icon: Package },
    { key: TAB_PROVEEDORES, label: 'Proveedores', icon: Truck },
    { key: TAB_INGRESOS, label: 'Ingresos de Mercadería', icon: FileInput },
  ]

  return (
    <div className="space-y-6 animate-fade-in-up">
      <PageHeader
        title="Control de Inventario"
        description="Gestión de productos, proveedores e ingresos de mercadería"
        actions={
          <RoleGate allowedRoles={['Administrador']}>
            {tab === TAB_PRODUCTOS && (
              <Button onClick={openNewProducto} variant="primary">
                <Plus className="w-4 h-4 mr-2" /> Nuevo Insumo
              </Button>
            )}
            {tab === TAB_PROVEEDORES && (
              <Button onClick={openNewProveedor} variant="primary">
                <Plus className="w-4 h-4 mr-2" /> Nuevo Proveedor
              </Button>
            )}
            {tab === TAB_INGRESOS && (
              <Button onClick={() => setShowIngresoForm(true)} variant="primary">
                <Plus className="w-4 h-4 mr-2" /> Nuevo Ingreso
              </Button>
            )}
          </RoleGate>
        }
      />

      <div className="flex gap-2 border-b border-slate-100 pb-px">
        {tabs.map(t => {
          const Icon = t.icon
          const active = tab === t.key
          return (
            <button
              key={t.key}
              onClick={() => setTab(t.key)}
              className={`inline-flex items-center px-4 py-2.5 rounded-t-xl text-sm font-bold transition-colors border-b-2 ${active ? 'bg-slate-50 text-indigo-600 border-indigo-500' : 'text-slate-400 border-transparent hover:text-slate-900'}`}
            >
              <Icon className="w-4 h-4 mr-2" /> {t.label}
            </button>
          )
        })}
      </div>

      {loading ? (
        <TableSkeleton />
      ) : (
        <>
          {tab === TAB_PRODUCTOS && (
            <DataTable columns={productoColumns} data={productos} emptyMessage="Inventario vacío. Registra tu primer insumo." />
          )}
          {tab === TAB_PROVEEDORES && (
            <DataTable columns={proveedorColumns} data={proveedores} emptyMessage="No hay proveedores registrados." />
          )}
          {tab === TAB_INGRESOS && (
            <DataTable
              columns={ingresoColumns}
              data={ingresos}
              emptyMessage="No hay ingresos de mercadería registrados."
              emptyAction={
                <RoleGate allowedRoles={['Administrador']}>
                  <Button onClick={() => setShowIngresoForm(true)} variant="primary" size="sm">
                    <Plus className="w-4 h-4 mr-1" /> Registrar el primer ingreso
                  </Button>
                </RoleGate>
              }
            />
          )}
        </>
      )}

      <Modal isOpen={showProductoForm} onClose={() => { setShowProductoForm(false); resetProductoForm(); }} title={editingProducto ? "Editar Insumo" : "Registrar Nuevo Insumo"} maxWidth="max-w-2xl">
        <form onSubmit={handleSaveProducto} className="space-y-4">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <Input label="Código (Ej. MED-01)" required type="text" value={productoForm.codigo} onChange={e => setProductoForm({...productoForm, codigo: e.target.value})} />
            <Input label="Código de Barras / EAN" type="text" placeholder="Ej. 7501234567890" value={productoForm.codigo_barra} onChange={e => setProductoForm({...productoForm, codigo_barra: e.target.value})} />
            <Input label="Nombre del Producto" required type="text" value={productoForm.nombre} onChange={e => setProductoForm({...productoForm, nombre: e.target.value})} />
            <div className="md:col-span-2">
              <Input label="Descripción (Opcional)" type="text" value={productoForm.descripcion} onChange={e => setProductoForm({...productoForm, descripcion: e.target.value})} />
            </div>
            <div className="md:col-span-2">
              <label className="block text-xs font-bold text-slate-400 uppercase tracking-widest mb-2">Foto del Producto</label>
              <div className="flex items-center gap-4">
                {productoForm.imagen ? (
                  <div className="relative w-20 h-20 rounded-xl border border-slate-200 overflow-hidden bg-white">
                    <img src={productoForm.imagen} alt="Vista previa" className="w-full h-full object-contain" />
                    <button
                      type="button"
                      onClick={() => setProductoForm(f => ({ ...f, imagen: '' }))}
                      className="absolute -top-1 -right-1 w-5 h-5 bg-rose-500 text-white rounded-full text-xs leading-none flex items-center justify-center hover:bg-rose-600"
                      title="Quitar foto"
                    >✕</button>
                  </div>
                ) : (
                  <div className="w-20 h-20 rounded-xl border border-dashed border-slate-300 bg-slate-50 flex items-center justify-center text-slate-400">
                    <Package className="w-7 h-7" />
                  </div>
                )}
                <div className="flex-1">
                  <input
                    type="file"
                    accept="image/*"
                    onChange={handleImagenFile}
                    className="w-full text-sm text-slate-500 file:mr-3 file:px-3 file:py-1.5 file:rounded-xl file:border-0 file:bg-indigo-50 file:text-indigo-600 file:font-bold file:cursor-pointer hover:file:bg-indigo-100"
                  />
                  <p className="mt-2 text-xs text-slate-400">JPG o PNG, máximo 1.5 MB. Esta foto se muestra en la tienda.</p>
                </div>
              </div>
            </div>
            <div>
              <label className="block text-xs font-bold text-slate-400 uppercase tracking-widest mb-2">Proveedor</label>
              <select className={selectCls} value={productoForm.proveedor_id} onChange={e => setProductoForm({...productoForm, proveedor_id: e.target.value})}>
                <option value="" className="bg-white">-- Sin proveedor --</option>
                {proveedores.map(p => <option key={p.id} value={p.id} className="bg-white">{p.nombre}</option>)}
              </select>
            </div>
            <Input label="Precio Unitario ($)" required type="number" step="0.01" value={productoForm.precio} onChange={e => setProductoForm({...productoForm, precio: e.target.value})} />
            <div>
              <label className="block text-xs font-bold text-slate-400 uppercase tracking-widest mb-2">Stock Actual</label>
              <input disabled value={productoForm.stock} className="w-full bg-white border border-slate-100 rounded-xl px-4 py-3 text-slate-400 cursor-not-allowed" />
              <p className="mt-2 text-xs font-medium text-indigo-600 flex items-center">
                <FileInput className="w-3.5 h-3.5 mr-1.5 flex-shrink-0" />
                El stock se registra en la pestaña Ingresos de Mercadería (proveedor y pago)
              </p>
            </div>
            <Input label="Stock Mínimo (Alerta)" required type="number" value={productoForm.stock_minimo} onChange={e => setProductoForm({...productoForm, stock_minimo: e.target.value})} />
          </div>
          <div className="flex justify-end space-x-3 pt-4">
            <Button type="button" variant="ghost" onClick={() => { setShowProductoForm(false); resetProductoForm(); }}>Cancelar</Button>
            <Button type="submit" variant="primary">{editingProducto ? "Guardar Cambios" : "Guardar Producto"}</Button>
          </div>
        </form>
      </Modal>

      <Modal isOpen={showProveedorForm} onClose={() => { setShowProveedorForm(false); resetProveedorForm(); }} title={editingProveedor ? "Editar Proveedor" : "Registrar Nuevo Proveedor"} maxWidth="max-w-2xl">
        <form onSubmit={handleSaveProveedor} className="space-y-4">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <Input label="RUC" required type="text" value={proveedorForm.ruc} onChange={e => setProveedorForm({...proveedorForm, ruc: e.target.value})} />
            <Input label="Nombre / Razón Social" required type="text" value={proveedorForm.nombre} onChange={e => setProveedorForm({...proveedorForm, nombre: e.target.value})} />
            <Input label="Teléfono" type="text" value={proveedorForm.telefono} onChange={e => setProveedorForm({...proveedorForm, telefono: e.target.value})} />
            <Input label="Email" type="email" value={proveedorForm.email} onChange={e => setProveedorForm({...proveedorForm, email: e.target.value})} />
            <div className="md:col-span-2">
              <Input label="Dirección" type="text" value={proveedorForm.direccion} onChange={e => setProveedorForm({...proveedorForm, direccion: e.target.value})} />
            </div>
          </div>
          <div className="flex justify-end space-x-3 pt-4">
            <Button type="button" variant="ghost" onClick={() => { setShowProveedorForm(false); resetProveedorForm(); }}>Cancelar</Button>
            <Button type="submit" variant="primary">{editingProveedor ? "Guardar Cambios" : "Guardar Proveedor"}</Button>
          </div>
        </form>
      </Modal>

      <Modal isOpen={showIngresoForm} onClose={() => setShowIngresoForm(false)} title="Registrar Ingreso de Mercadería" maxWidth="max-w-3xl">
        <form onSubmit={handleSaveIngreso} className="space-y-5">
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <div>
              <label className="block text-xs font-bold text-slate-400 uppercase tracking-widest mb-2">Proveedor</label>
              <select required className={selectCls} value={ingresoForm.proveedor_id} onChange={e => setIngresoForm({...ingresoForm, proveedor_id: e.target.value})}>
                <option value="" className="bg-white">-- Seleccionar proveedor --</option>
                {proveedores.map(p => <option key={p.id} value={p.id} className="bg-white">{p.nombre} ({p.ruc})</option>)}
              </select>
              {proveedores.length === 0 && (
                <div className="mt-3 p-3 rounded-xl border border-amber-200 bg-amber-50 text-sm">
                  <p className="font-bold text-amber-700">No hay proveedores registrados.</p>
                  <p className="text-amber-600 text-xs mt-1">Regístralo primero en la pestaña Proveedores.</p>
                  <Button type="button" variant="secondary" size="sm" className="mt-2" onClick={() => irATab(TAB_PROVEEDORES)}>
                    <Truck className="w-4 h-4 mr-2" /> Ir a Proveedores
                  </Button>
                </div>
              )}
            </div>
            <div>
              <label className="block text-xs font-bold text-slate-400 uppercase tracking-widest mb-2">Tipo de Pago</label>
              <select className={selectCls} value={ingresoForm.tipo_pago} onChange={e => setIngresoForm({...ingresoForm, tipo_pago: e.target.value})}>
                <option className="bg-white">Contado</option>
                <option className="bg-white">Crédito</option>
                <option className="bg-white">Transferencia</option>
              </select>
            </div>
            <Input label="Nº Factura / Boleta" type="text" value={ingresoForm.numero_factura} onChange={e => setIngresoForm({...ingresoForm, numero_factura: e.target.value})} />
          </div>

          <div className="space-y-3">
            <div className="flex items-center justify-between">
              <p className="text-sm font-bold text-slate-600 uppercase tracking-widest">Detalle de Productos</p>
              <Button type="button" variant="secondary" size="sm" onClick={addIngresoItem}>
                <PlusCircle className="w-4 h-4 mr-2" /> Agregar Producto
              </Button>
            </div>
            <div className="overflow-x-auto rounded-xl border border-slate-200">
              <table className="w-full text-left border-collapse min-w-[520px]">
                <thead>
                  <tr className="border-b border-slate-200 bg-slate-50">
                    <th className="px-4 py-3 text-xs font-bold text-slate-400 uppercase tracking-widest">Producto</th>
                    <th className="px-4 py-3 text-xs font-bold text-slate-400 uppercase tracking-widest w-24">Cant.</th>
                    <th className="px-4 py-3 text-xs font-bold text-slate-400 uppercase tracking-widest w-32">P. Unitario ($)</th>
                    <th className="px-4 py-3 text-xs font-bold text-slate-400 uppercase tracking-widest w-32">Subtotal</th>
                    <th className="w-12"></th>
                  </tr>
                </thead>
                <tbody>
                  {ingresoItems.map((item, i) => {
                    const sub = (parseFloat(item.precio_unitario) || 0) * (parseInt(item.cantidad) || 0)
                    return (
                      <tr key={i} className="border-b border-slate-100 last:border-0">
                        <td className="px-4 py-2">
                          <select className={selectCls} value={item.producto_id} onChange={e => {
                            const pid = e.target.value
                            updateIngresoItem(i, 'producto_id', pid)
                            if (pid) {
                              const p = productos.find(pp => pp.id === parseInt(pid))
                              if (p && (parseFloat(item.precio_unitario) === 0 || item.precio_unitario === '')) {
                                updateIngresoItem(i, 'precio_unitario', p.precio)
                              }
                            }
                          }}>
                            <option value="" className="bg-white">-- Seleccionar producto --</option>
                            {productos.map(p => <option key={p.id} value={p.id} className="bg-white">{p.nombre} (stock: {p.stock})</option>)}
                          </select>
                        </td>
                        <td className="px-4 py-2">
                          <input type="number" min="1" className={selectCls} value={item.cantidad} onChange={e => updateIngresoItem(i, 'cantidad', e.target.value)} />
                        </td>
                        <td className="px-4 py-2">
                          <input type="number" min="0" step="0.01" className={selectCls} value={item.precio_unitario} onChange={e => updateIngresoItem(i, 'precio_unitario', e.target.value)} />
                        </td>
                        <td className="px-4 py-2 text-sm font-bold text-slate-900">${sub.toFixed(2)}</td>
                        <td className="px-4 py-2">
                          <button type="button" onClick={() => removeIngresoItem(i)} className="text-rose-600 hover:text-rose-600 p-1" title="Quitar">
                            <MinusCircle className="w-4 h-4" />
                          </button>
                        </td>
                      </tr>
                    )
                  })}
                </tbody>
              </table>
            </div>
            {productos.length === 0 && (
              <div className="p-3 rounded-xl border border-amber-200 bg-amber-50 text-sm">
                <p className="font-bold text-amber-700">No hay productos registrados.</p>
                <p className="text-amber-600 text-xs mt-1">Regístralo primero en la pestaña Productos. El stock inicial se suma con este ingreso.</p>
                <Button type="button" variant="secondary" size="sm" className="mt-2" onClick={() => irATab(TAB_PRODUCTOS)}>
                  <Package className="w-4 h-4 mr-2" /> Ir a Productos
                </Button>
              </div>
            )}
          </div>

          <div className="flex items-center justify-between pt-2">
            <span className="text-sm font-bold text-slate-400 uppercase tracking-widest">Total del Ingreso</span>
            <span className="text-2xl font-black text-indigo-600">${ingresoTotal.toFixed(2)}</span>
          </div>

          <div className="flex justify-end space-x-3 pt-2">
            <Button type="button" variant="ghost" onClick={() => setShowIngresoForm(false)}>Cancelar</Button>
            <Button type="submit" variant="primary">Registrar Ingreso</Button>
          </div>
        </form>
      </Modal>

      <Modal isOpen={!!ingresoDetail} onClose={() => setIngresoDetail(null)} title="Detalle del Ingreso de Mercadería" maxWidth="max-w-2xl">
        {ingresoDetail && (
          <div className="space-y-4">
            <div className="grid grid-cols-2 md:grid-cols-4 gap-4 text-sm">
              <div>
                <p className="text-xs font-bold text-slate-500 uppercase tracking-widest mb-1">Proveedor</p>
                <p className="font-bold text-indigo-600">{ingresoDetail.proveedor_nombre}</p>
              </div>
              <div>
                <p className="text-xs font-bold text-slate-500 uppercase tracking-widest mb-1">Fecha</p>
                <p className="text-slate-900">{new Date(ingresoDetail.fecha).toLocaleString('es-ES')}</p>
              </div>
              <div>
                <p className="text-xs font-bold text-slate-500 uppercase tracking-widest mb-1">Tipo de Pago</p>
                <p className="text-slate-900">{ingresoDetail.tipo_pago}</p>
              </div>
              <div>
                <p className="text-xs font-bold text-slate-500 uppercase tracking-widest mb-1">Nº Factura</p>
                <p className="font-mono text-slate-900">{ingresoDetail.numero_factura || '—'}</p>
              </div>
            </div>

            <div className="overflow-x-auto rounded-xl border border-slate-200">
              <table className="w-full text-left border-collapse min-w-[420px]">
                <thead>
                  <tr className="border-b border-slate-200 bg-slate-50">
                    <th className="px-4 py-3 text-xs font-bold text-slate-400 uppercase tracking-widest">Producto</th>
                    <th className="px-4 py-3 text-xs font-bold text-slate-400 uppercase tracking-widest">Cant.</th>
                    <th className="px-4 py-3 text-xs font-bold text-slate-400 uppercase tracking-widest">P. Unitario</th>
                    <th className="px-4 py-3 text-xs font-bold text-slate-400 uppercase tracking-widest">Subtotal</th>
                  </tr>
                </thead>
                <tbody>
                  {(ingresoDetail.detalles || []).map(d => (
                    <tr key={d.id} className="border-b border-slate-100 last:border-0">
                      <td className="px-4 py-3 text-slate-900 font-medium">{d.producto_nombre || `Producto #${d.producto_id}`}</td>
                      <td className="px-4 py-3 text-slate-600">{d.cantidad}</td>
                      <td className="px-4 py-3 text-slate-600">${d.precio_unitario.toFixed(2)}</td>
                      <td className="px-4 py-3 text-slate-600">${d.subtotal.toFixed(2)}</td>
                    </tr>
                  ))}
                </tbody>
                <tfoot>
                  <tr className="border-t border-slate-200 bg-slate-50">
                    <td colSpan="3" className="px-4 py-3 text-sm font-bold text-slate-400 uppercase tracking-widest">Total</td>
                    <td className="px-4 py-3 text-lg font-black text-indigo-600">${ingresoDetail.total.toFixed(2)}</td>
                  </tr>
                </tfoot>
              </table>
            </div>

            <div className="flex justify-end gap-2">
              <RoleGate allowedRoles={['Administrador']}>
                <Button type="button" variant="danger" onClick={() => handleDeleteIngreso(ingresoDetail)}>
                  <Trash2 className="w-4 h-4 mr-2" /> Eliminar y Revertir Stock
                </Button>
              </RoleGate>
              <Button type="button" variant="ghost" onClick={() => setIngresoDetail(null)}>Cerrar</Button>
            </div>
          </div>
        )}
      </Modal>
    </div>
  )
}
