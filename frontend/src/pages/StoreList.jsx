import React, { useState, useEffect } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { Hexagon, ArrowLeft, ShoppingCart, Plus, Minus, Trash2, CreditCard, AlertCircle, CheckCircle2, PackageSearch, Shield } from 'lucide-react';
import api from '../api/axiosConfig';
import { useAuthStore } from '../store/authStore';
import { getProductImage } from '../data/storeImages';

export default function StoreList() {
  const [productos, setProductos] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  
  // Cart state
  const [cart, setCart] = useState(() => {
    const saved = localStorage.getItem('sirbull_cart');
    return saved ? JSON.parse(saved) : [];
  });
  const [isCartOpen, setIsCartOpen] = useState(false);
  const [checkoutStatus, setCheckoutStatus] = useState(null); // 'loading', 'success', 'error'
  const [checkoutError, setCheckoutError] = useState('');
  
  // Product details modal state
  const [selectedProduct, setSelectedProduct] = useState(null);

  // Auth Alert state
  const [showAuthAlert, setShowAuthAlert] = useState(false);

  const { isAuthenticated, role } = useAuthStore();
  const navigate = useNavigate();

  // Fetch products
  useEffect(() => {
    const fetchProductos = async () => {
      try {
        const res = await api.get('/api/productos');
        // Filtramos para no mostrar productos sin stock (o sí, pero deshabilitados)
        setProductos(res.data);
      } catch (err) {
        setError("No se pudieron cargar los productos en este momento.");
      } finally {
        setLoading(false);
      }
    };
    fetchProductos();
  }, []);

  // Sync cart to localStorage
  useEffect(() => {
    localStorage.setItem('sirbull_cart', JSON.stringify(cart));
  }, [cart]);

  const addToCart = (prod) => {
    setCart(prev => {
      const exists = prev.find(item => item.id === prod.id);
      if (exists) {
        if (exists.cantidad >= prod.stock) return prev; // Limit to stock
        return prev.map(item => item.id === prod.id ? { ...item, cantidad: item.cantidad + 1 } : item);
      }
      return [...prev, { ...prod, cantidad: 1 }];
    });
    setIsCartOpen(true);
  };

  const updateQuantity = (id, delta) => {
    setCart(prev => prev.map(item => {
      if (item.id === id) {
        const newQty = item.cantidad + delta;
        if (newQty < 1) return item;
        if (newQty > item.stock) return item;
        return { ...item, cantidad: newQty };
      }
      return item;
    }));
  };

  const removeFromCart = (id) => {
    setCart(prev => prev.filter(item => item.id !== id));
  };

  const cartTotal = cart.reduce((acc, item) => acc + (item.precio * item.cantidad), 0);
  const cartItemsCount = cart.reduce((acc, item) => acc + item.cantidad, 0);

  const handleCheckout = async () => {
    if (!isAuthenticated) {
      setShowAuthAlert(true);
      return;
    }
    
    // Solo clientes o roles autorizados pueden comprar (nuestro backend adaptado permite Clientes)
    setCheckoutStatus('loading');
    setCheckoutError('');

    try {
      const payload = {
        cliente_id: 0, // El backend lo asignará automáticamente para el Cliente logueado
        metodo_pago: "Tarjeta de Crédito",
        detalles: cart.map(item => ({
          producto_id: item.id,
          cantidad: item.cantidad,
          precio_unitario: item.precio
        }))
      };

      await api.post('/api/ventas', payload);
      
      setCheckoutStatus('success');
      setCart([]); // Clear cart
      setTimeout(() => {
        setIsCartOpen(false);
        setCheckoutStatus(null);
        // Refresh products to show updated stock
        setLoading(true);
        api.get('/api/productos').then(res => {
          setProductos(res.data);
          setLoading(false);
        });
      }, 3000);

    } catch (err) {
      setCheckoutStatus('error');
      setCheckoutError(err.response?.data?.detail || "Ocurrió un error al procesar el pago. Por favor, intenta de nuevo.");
    }
  };

  return (
    <div className="min-h-screen bg-[#06030F] font-sans text-slate-300 relative overflow-x-hidden selection:bg-cyan-500 selection:text-white">
      
      {/* Background Deep Effects */}
      <div className="fixed inset-0 pointer-events-none z-0 overflow-hidden">
        <div className="absolute inset-0 bg-grid-white opacity-[0.02]"></div>
        <div className="absolute top-[20%] left-[10%] w-[500px] h-[500px] rounded-full bg-cyan-600/10 blur-[150px] mix-blend-screen"></div>
        <div className="absolute bottom-[10%] right-[10%] w-[600px] h-[600px] rounded-full bg-fuchsia-600/10 blur-[150px] mix-blend-screen"></div>
      </div>

      {/* Navbar */}
      <nav className="relative z-40 pt-6 pb-4 border-b border-white/5 bg-[#06030F]/80 backdrop-blur-md sticky top-0">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 flex justify-between items-center h-16">
          <Link to="/" className="flex items-center group cursor-pointer">
            <ArrowLeft className="w-5 h-5 text-slate-400 group-hover:text-cyan-400 mr-4 transition-colors" />
            <Hexagon className="w-8 h-8 text-cyan-400 fill-cyan-400/20 mr-3" />
            <span className="text-xl font-bold tracking-widest text-white uppercase mt-1">SIRBULL PET</span>
          </Link>
          <div className="flex items-center space-x-6">
            <span className="text-sm font-bold text-slate-400 uppercase tracking-widest hidden sm:block">
              Pet Shop
            </span>
            <button 
              onClick={() => setIsCartOpen(true)}
              className="relative p-2 text-slate-300 hover:text-cyan-400 transition-colors group"
            >
              <ShoppingCart className="w-6 h-6" />
              {cartItemsCount > 0 && (
                <span className="absolute -top-1 -right-1 bg-cyan-500 text-white text-[10px] font-bold w-5 h-5 rounded-full flex items-center justify-center animate-bounce">
                  {cartItemsCount}
                </span>
              )}
            </button>
          </div>
        </div>
      </nav>

      {/* Header */}
      <div className="relative z-10 max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 mt-12 mb-12 text-center animate-fade-in-up">
        <h1 className="text-4xl md:text-6xl font-extrabold tracking-tight text-white mb-4 uppercase">
          Nutrición y <span className="text-transparent bg-clip-text bg-gradient-to-r from-cyan-400 to-fuchsia-500">Cuidado</span>
        </h1>
        <p className="text-lg text-slate-400 max-w-2xl mx-auto">
          Productos seleccionados por nuestros veterinarios para asegurar la salud y felicidad de tu compañero.
        </p>
      </div>

      {/* Products Grid */}
      <div className="relative z-10 max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 pb-32">
        {loading ? (
          <div className="flex justify-center p-20">
            <div className="animate-spin rounded-full h-16 w-16 border-b-2 border-cyan-500"></div>
          </div>
        ) : error ? (
          <div className="text-center p-12 bg-red-500/10 border border-red-500/20 rounded-3xl">
            <AlertCircle className="w-12 h-12 text-red-500 mx-auto mb-4" />
            <p className="text-red-400">{error}</p>
          </div>
        ) : productos.length === 0 ? (
          <div className="text-center p-20 bg-white/5 border border-white/10 rounded-3xl">
            <PackageSearch className="w-16 h-16 text-slate-600 mx-auto mb-4" />
            <h3 className="text-xl font-bold text-white mb-2">Tienda en Mantenimiento</h3>
            <p className="text-slate-400">Pronto agregaremos nuevos productos a nuestro catálogo.</p>
          </div>
        ) : (
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-6">
            {productos.map((prod) => {
              const imageUrl = getProductImage(prod.nombre);
              const isOutOfStock = prod.stock <= 0;
              
              return (
                <div key={prod.id} className="bg-[#0f0a1c] border border-white/5 rounded-3xl overflow-hidden shadow-xl group hover:border-cyan-500/30 hover:-translate-y-1 transition-all duration-300 flex flex-col cursor-pointer" onClick={() => setSelectedProduct({ ...prod, imageUrl })}>
                  <div className="h-48 overflow-hidden relative bg-slate-900">
                    <img src={imageUrl} alt={prod.nombre} className={`w-full h-full object-cover group-hover:scale-110 transition-transform duration-700 ${isOutOfStock ? 'grayscale opacity-50' : ''}`} />
                    {isOutOfStock && (
                      <div className="absolute inset-0 flex items-center justify-center bg-black/40 backdrop-blur-sm">
                        <span className="bg-red-500 text-white font-bold text-xs uppercase tracking-widest px-4 py-1 rounded-full shadow-[0_0_15px_rgba(239,68,68,0.5)]">Agotado</span>
                      </div>
                    )}
                  </div>
                  <div className="p-6 flex flex-col flex-grow">
                    <div className="flex justify-between items-start mb-2">
                      <h3 className="text-lg font-bold text-white leading-tight pr-2">{prod.nombre}</h3>
                      <span className="text-cyan-400 font-bold font-mono">${prod.precio.toFixed(2)}</span>
                    </div>
                    {prod.descripcion && (
                      <p className="text-slate-500 text-xs mb-4 line-clamp-2">{prod.descripcion}</p>
                    )}
                    <div className="mt-auto pt-4 flex items-center justify-between border-t border-white/5">
                      <span className="text-xs text-slate-500 font-mono">Stock: {prod.stock}</span>
                      <button 
                        onClick={(e) => { e.stopPropagation(); addToCart(prod); }}
                        disabled={isOutOfStock}
                        className={`p-2 rounded-full transition-all ${isOutOfStock ? 'bg-slate-800 text-slate-600 cursor-not-allowed' : 'bg-white/5 text-cyan-400 hover:bg-cyan-500 hover:text-white shadow-[0_0_10px_rgba(34,211,238,0)] hover:shadow-[0_0_15px_rgba(34,211,238,0.4)]'}`}
                      >
                        <ShoppingCart className="w-5 h-5" />
                      </button>
                    </div>
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </div>

      {/* Shopping Cart Modal (Off-canvas) */}
      {isCartOpen && (
        <div className="fixed inset-0 z-50 flex justify-end">
          {/* Backdrop */}
          <div 
            className="absolute inset-0 bg-slate-950/80 backdrop-blur-sm animate-fade-in"
            onClick={() => setIsCartOpen(false)}
          ></div>
          
          {/* Sidebar */}
          <div className="relative w-full max-w-md bg-[#0f0a1c] border-l border-white/10 h-full flex flex-col shadow-2xl animate-slide-in-right z-10">
            {/* Cart Header */}
            <div className="p-6 border-b border-white/5 flex justify-between items-center bg-slate-900/50">
              <h2 className="text-2xl font-bold text-white flex items-center">
                <ShoppingCart className="w-6 h-6 mr-3 text-cyan-400" /> Mi Carrito
              </h2>
              <button 
                onClick={() => setIsCartOpen(false)}
                className="text-slate-400 hover:text-white bg-white/5 p-2 rounded-full transition-colors"
              >
                ✕
              </button>
            </div>

            {/* Cart Items */}
            <div className="flex-1 overflow-y-auto p-6 space-y-4 custom-scrollbar">
              {cart.length === 0 ? (
                <div className="text-center text-slate-500 mt-20">
                  <ShoppingCart className="w-16 h-16 mx-auto mb-4 opacity-20" />
                  <p>Tu carrito está vacío.</p>
                </div>
              ) : (
                cart.map(item => (
                  <div key={item.id} className="flex bg-white/5 border border-white/5 rounded-2xl p-4 animate-fade-in-up">
                    <img src={getProductImage(item.nombre)} alt={item.nombre} className="w-20 h-20 object-cover rounded-xl bg-slate-900" />
                    <div className="ml-4 flex-1 flex flex-col justify-between">
                      <div>
                        <div className="flex justify-between items-start">
                          <h4 className="font-bold text-white text-sm line-clamp-1 pr-2">{item.nombre}</h4>
                          <button onClick={() => removeFromCart(item.id)} className="text-slate-500 hover:text-red-400 transition-colors">
                            <Trash2 className="w-4 h-4" />
                          </button>
                        </div>
                        <span className="text-cyan-400 font-mono text-xs font-bold">${item.precio.toFixed(2)}</span>
                      </div>
                      <div className="flex items-center space-x-3 mt-2 bg-slate-950 w-fit px-2 py-1 rounded-lg border border-white/5">
                        <button onClick={() => updateQuantity(item.id, -1)} className="text-slate-400 hover:text-white"><Minus className="w-3 h-3" /></button>
                        <span className="text-xs font-bold text-white min-w-[1.5rem] text-center">{item.cantidad}</span>
                        <button onClick={() => updateQuantity(item.id, 1)} className="text-slate-400 hover:text-white" disabled={item.cantidad >= item.stock}><Plus className="w-3 h-3" /></button>
                      </div>
                    </div>
                  </div>
                ))
              )}
            </div>

            {/* Cart Footer / Checkout */}
            {cart.length > 0 && (
              <div className="p-6 border-t border-white/5 bg-slate-900/50">
                <div className="space-y-3 mb-6">
                  <div className="flex justify-between text-sm text-slate-400">
                    <span>Subtotal</span>
                    <span className="font-mono">${cartTotal.toFixed(2)}</span>
                  </div>
                  <div className="flex justify-between text-sm text-slate-400">
                    <span>Impuestos (Incluidos)</span>
                    <span className="font-mono">--</span>
                  </div>
                  <div className="flex justify-between text-xl font-bold text-white pt-3 border-t border-white/10">
                    <span>Total</span>
                    <span className="font-mono text-cyan-400">${cartTotal.toFixed(2)}</span>
                  </div>
                </div>

                {checkoutStatus === 'success' ? (
                  <div className="bg-green-500/10 border border-green-500/20 text-green-400 p-4 rounded-2xl flex items-center justify-center animate-fade-in-up">
                    <CheckCircle2 className="w-5 h-5 mr-2" />
                    <span className="font-bold">¡Pago exitoso! Procesando envío...</span>
                  </div>
                ) : checkoutStatus === 'loading' ? (
                  <button disabled className="w-full py-4 rounded-xl font-bold bg-cyan-600/50 text-white/50 flex justify-center items-center cursor-not-allowed">
                    <div className="animate-spin rounded-full h-5 w-5 border-b-2 border-white mr-3"></div>
                    Procesando pago...
                  </button>
                ) : (
                  <>
                    {checkoutError && <p className="text-red-400 text-xs mb-3 text-center">{checkoutError}</p>}
                    <button 
                      onClick={handleCheckout}
                      className="w-full py-4 rounded-xl font-bold text-white bg-gradient-to-r from-cyan-500 to-blue-600 hover:from-cyan-400 hover:to-blue-500 shadow-[0_0_20px_rgba(6,182,212,0.4)] hover:shadow-[0_0_30px_rgba(6,182,212,0.6)] transition-all hover:-translate-y-1 flex justify-center items-center"
                    >
                      <CreditCard className="w-5 h-5 mr-2" />
                      Proceder al Pago Seguros
                    </button>
                  </>
                )}
                
                {!isAuthenticated && checkoutStatus !== 'success' && (
                  <p className="text-center text-xs text-slate-500 mt-4">
                    Se requerirá <Link to="/login" className="text-cyan-400 hover:underline" onClick={() => setIsCartOpen(false)}>iniciar sesión</Link> como cliente para completar la compra.
                  </p>
                )}
              </div>
            )}
          </div>
        </div>
      )}

      {/* Product Details Modal (Expandable Card Style) */}
      {selectedProduct && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4">
          <div 
            className="absolute inset-0 bg-slate-950/60 backdrop-blur-md animate-fade-in"
            onClick={() => setSelectedProduct(null)}
          ></div>
          <div className="relative bg-[#0f0a1c] border border-white/10 rounded-3xl w-full max-w-2xl overflow-hidden shadow-[0_0_50px_rgba(6,182,212,0.15)] animate-modal-bounce flex flex-col md:flex-row">
            
            <button 
              onClick={() => setSelectedProduct(null)}
              className="absolute top-4 right-4 z-20 bg-black/50 text-white/70 hover:text-white w-8 h-8 rounded-full flex items-center justify-center backdrop-blur-md transition-colors"
            >
              ✕
            </button>

            <div className="md:w-2/5 h-64 md:h-auto relative bg-slate-900">
              <img src={selectedProduct.imageUrl} alt={selectedProduct.nombre} className="w-full h-full object-cover" />
              <div className="absolute inset-0 bg-gradient-to-t from-[#0f0a1c] to-transparent md:bg-gradient-to-r"></div>
            </div>

            <div className="p-8 md:w-3/5 flex flex-col">
              <div className="flex items-center text-xs font-bold text-cyan-400 uppercase tracking-widest mb-3">
                <PackageSearch className="w-4 h-4 mr-2" /> Detalles
              </div>
              <h2 className="text-2xl font-bold text-white mb-2 leading-tight">{selectedProduct.nombre}</h2>
              <span className="text-xl font-bold text-cyan-400 font-mono mb-6">${selectedProduct.precio.toFixed(2)}</span>
              
              <div className="text-slate-400 text-sm leading-relaxed mb-8 flex-grow">
                {selectedProduct.descripcion || "Este producto no tiene una descripción detallada en este momento. Consulta con nuestros veterinarios para más información."}
              </div>

              <div className="flex items-center justify-between border-t border-white/10 pt-6">
                <div className="text-sm">
                  <span className="text-slate-500">Disponibilidad: </span>
                  <span className={selectedProduct.stock > 0 ? "text-green-400 font-bold" : "text-red-400 font-bold"}>
                    {selectedProduct.stock > 0 ? `${selectedProduct.stock} en stock` : 'Agotado'}
                  </span>
                </div>
                <button 
                  onClick={() => {
                    addToCart(selectedProduct);
                    setSelectedProduct(null);
                  }}
                  disabled={selectedProduct.stock <= 0}
                  className={`px-5 py-2.5 rounded-full font-bold flex items-center transition-all ${selectedProduct.stock <= 0 ? 'bg-slate-800 text-slate-500 cursor-not-allowed' : 'bg-cyan-500 text-white hover:bg-cyan-400 hover:shadow-[0_0_20px_rgba(6,182,212,0.4)] hover:-translate-y-0.5'}`}
                >
                  <ShoppingCart className="w-4 h-4 mr-2" /> Agregar
                </button>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Auth Alert Modal */}
      {showAuthAlert && (
        <div className="fixed inset-0 z-[60] flex items-center justify-center p-4">
          <div className="absolute inset-0 bg-slate-950/80 backdrop-blur-sm animate-fade-in" onClick={() => setShowAuthAlert(false)}></div>
          <div className="relative bg-[#0f0a1c] border border-cyan-500/30 rounded-3xl w-full max-w-md overflow-hidden shadow-[0_0_50px_rgba(6,182,212,0.2)] animate-modal-bounce p-8 text-center">
            <Shield className="w-16 h-16 text-cyan-400 mx-auto mb-6" />
            <h2 className="text-2xl font-bold text-white mb-2">Identificación Requerida</h2>
            <p className="text-slate-400 mb-8 leading-relaxed">
              Para realizar una compra, necesitas acceder a tu cuenta. Esto nos permite asociar tu pedido y darte seguimiento clínico.
            </p>
            <div className="space-y-4">
              <button 
                onClick={() => navigate('/login')}
                className="w-full bg-cyan-500 text-slate-900 font-extrabold py-3.5 rounded-xl hover:bg-cyan-400 transition-all shadow-[0_0_15px_rgba(34,211,238,0.3)]"
              >
                INICIAR SESIÓN
              </button>
              <button 
                onClick={() => navigate('/')}
                className="w-full bg-transparent border border-white/10 text-white font-bold py-3.5 rounded-xl hover:bg-white/5 transition-all"
              >
                Volver al Inicio (Para Registro)
              </button>
            </div>
            <button 
              onClick={() => setShowAuthAlert(false)}
              className="absolute top-4 right-4 text-slate-500 hover:text-white bg-white/5 w-8 h-8 rounded-full flex items-center justify-center transition-colors"
            >
              ✕
            </button>
          </div>
        </div>
      )}

    </div>
  );
}
