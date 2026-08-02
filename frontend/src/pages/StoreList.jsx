import React, { useState, useEffect } from 'react';
import { useToast } from '../components/ui/ToastProvider';
import { TableSkeleton } from '../components/ui/Skeleton';
import { Link, useNavigate } from 'react-router-dom';
import { Hexagon, ArrowLeft, ShoppingCart, Plus, Minus, Trash2, CreditCard, AlertCircle, CheckCircle2, PackageSearch, Shield } from 'lucide-react';
import api from '../api/axiosConfig';
import { useAuthStore } from '../store/authStore';
import { getProductImage } from '../data/storeImages';
import Card from '../components/ui/Card';
import Button from '../components/ui/Button';

export default function StoreList() {
  const toast = useToast();
  const [productos, setProductos] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  
  // Cart state
  const [cart, setCart] = useState(() => {
    const saved = localStorage.getItem('sirbull_cart');
    return saved ? JSON.parse(saved) : [];
  });
  const [isCartOpen, setIsCartOpen] = useState(false);
  const [checkoutStatus, setCheckoutStatus] = useState(null); 
  const [checkoutError, setCheckoutError] = useState('');
  
  const [selectedProduct, setSelectedProduct] = useState(null);
  const [showAuthAlert, setShowAuthAlert] = useState(false);

  const { isAuthenticated, role } = useAuthStore();
  const navigate = useNavigate();

  useEffect(() => {
    const fetchProductos = async () => {
      try {
        const res = await api.get('/api/productos');
        setProductos(res.data);
      } catch (err) {
        setError("No se pudieron cargar los productos en este momento.");
        toast.error("No se pudieron cargar los productos en este momento.");
      } finally {
        setLoading(false);
      }
    };
    fetchProductos();
  }, []);

  useEffect(() => {
    localStorage.setItem('sirbull_cart', JSON.stringify(cart));
  }, [cart]);

  const addToCart = (prod) => {
    if (!isAuthenticated) {
      setShowAuthAlert(true);
      return;
    }
    const exists = cart.find(item => item.id === prod.id);
    if (exists) {
      if (exists.cantidad >= prod.stock) {
        toast.info("Stock máximo alcanzado.");
        return;
      }
      setCart(cart.map(item => item.id === prod.id ? { ...item, cantidad: item.cantidad + 1 } : item));
    } else {
      setCart([...cart, { ...prod, cantidad: 1 }]);
    }
    setIsCartOpen(true);
  };

  const updateQty = (id, delta) => {
    setCart(cart.map(item => {
      if (item.id === id) {
        const newQty = item.cantidad + delta;
        if (newQty > 0 && newQty <= item.stock) return { ...item, cantidad: newQty };
      }
      return item;
    }));
  };

  const removeFromCart = (id) => setCart(cart.filter(item => item.id !== id));
  const cartTotal = cart.reduce((acc, item) => acc + (item.precio * item.cantidad), 0);
  const cartItemsCount = cart.reduce((acc, item) => acc + item.cantidad, 0);

  const handleCheckout = async () => {
    if (!isAuthenticated) {
      setShowAuthAlert(true);
      return;
    }
    if (cart.length === 0) return;
    
    setCheckoutStatus('loading');
    setCheckoutError('');

    try {
      // Create order via API (this assumes endpoint handles online customer orders)
      const payload = {
        metodo_pago: 'Tarjeta', // Simplification for online store
        detalles: cart.map(c => ({
          producto_id: c.id,
          cantidad: c.cantidad,
          precio_unitario: c.precio
        }))
      };
      
      await api.post('/api/ventas', payload);
      setCheckoutStatus('success');
      setCart([]);
      
    } catch (err) {
      setCheckoutStatus('error');
      setCheckoutError("Error al procesar la compra. Revisa tu conexión o contacta soporte.");
    }
  };

  return (
    <div className="min-h-screen bg-[#06030F] font-sans text-slate-300 relative overflow-x-hidden selection:bg-cyan-500 selection:text-white">
      
      {/* Background Deep Effects */}
      <div className="fixed inset-0 pointer-events-none z-0 overflow-hidden">
        <div className="absolute inset-0 bg-grid-white opacity-[0.02]"></div>
        <div className="absolute top-[20%] right-[-10%] w-[600px] h-[600px] rounded-full bg-cyan-600/10 blur-[150px] mix-blend-screen"></div>
        <div className="absolute bottom-[-10%] left-[-10%] w-[500px] h-[500px] rounded-full bg-blue-600/10 blur-[120px] mix-blend-screen"></div>
      </div>

      {/* Navbar Minimal */}
      <nav className="relative z-50 pt-6 pb-4 border-b border-white/5 bg-[#06030F]/80 backdrop-blur-md">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 flex justify-between items-center h-16">
          <Link to="/" className="flex items-center group cursor-pointer">
            <ArrowLeft className="w-5 h-5 text-slate-400 group-hover:text-cyan-400 mr-4 transition-colors" />
            <Hexagon className="w-8 h-8 text-cyan-400 fill-cyan-400/20 mr-3" />
            <span className="text-xl font-bold tracking-widest text-white uppercase mt-1">SIRBULL PET</span>
          </Link>
          <div className="flex items-center space-x-6">
            <button 
              onClick={() => setIsCartOpen(!isCartOpen)}
              className="relative text-slate-400 hover:text-cyan-400 transition-colors"
            >
              <ShoppingCart className="w-6 h-6" />
              {cartItemsCount > 0 && (
                <span className="absolute -top-2 -right-2 bg-cyan-500 text-black text-xs font-bold w-5 h-5 flex items-center justify-center rounded-full animate-pulse-slow">
                  {cartItemsCount}
                </span>
              )}
            </button>
            <div className="text-sm font-bold text-slate-400 uppercase tracking-widest hidden sm:block">
              Tienda Oficial
            </div>
          </div>
        </div>
      </nav>

      {/* Auth Alert */}
      {showAuthAlert && (
        <div className="fixed top-24 left-1/2 transform -translate-x-1/2 z-50 animate-fade-in-up">
          <div className="bg-red-500/90 backdrop-blur-md text-white px-6 py-4 rounded-2xl shadow-2xl flex items-center border border-red-400/30">
            <AlertCircle className="w-6 h-6 mr-3" />
            <div>
              <p className="font-bold">Inicia sesión para comprar</p>
              <p className="text-sm text-red-100">Necesitas una cuenta para agregar productos al carrito.</p>
            </div>
            <button 
              onClick={() => navigate('/login')}
              className="ml-6 bg-white text-red-500 px-4 py-2 rounded-xl text-sm font-bold hover:bg-red-50 transition-colors"
            >
              Ir al Login
            </button>
            <button onClick={() => setShowAuthAlert(false)} className="ml-2 text-white/70 hover:text-white p-2">✕</button>
          </div>
        </div>
      )}

      <div className="relative z-10 max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 mt-12 mb-20 flex flex-col lg:flex-row gap-12">
        
        {/* Main Store Content */}
        <div className={`flex-1 transition-all duration-500 ${isCartOpen ? 'lg:pr-12 lg:w-2/3' : 'w-full'}`}>
          <div className="mb-12 animate-fade-in-up">
            <h1 className="text-4xl md:text-6xl font-extrabold tracking-tight text-white leading-[1.1] mb-6 uppercase">
              Nutrición & <span className="text-transparent bg-clip-text bg-gradient-to-r from-cyan-400 to-blue-500">Cuidado</span>
            </h1>
            <p className="text-xl text-slate-400 max-w-2xl leading-relaxed">
              Productos seleccionados por nuestros veterinarios para garantizar la salud integral de tu mascota.
            </p>
          </div>

          {loading ? (
            <div className="flex justify-center p-32">
              <div className="animate-spin rounded-full h-16 w-16 border-t-2 border-b-2 border-cyan-500"></div>
            </div>
          ) : error ? (
            <div className="bg-red-500/10 border border-red-500/20 rounded-2xl p-8 text-center text-red-400">
              <AlertCircle className="w-12 h-12 mx-auto mb-4 opacity-50" />
              <p className="text-xl font-bold">{error}</p>
            </div>
          ) : (
            <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-3 gap-8">
              {productos.filter(p => p.stock > 0).map((prod) => (
                <Card 
                  key={prod.id} 
                  variant="spotlight" 
                  className="flex flex-col group p-0 overflow-hidden"
                >
                  <div 
                    className="h-64 bg-slate-900 flex items-center justify-center p-8 relative overflow-hidden cursor-pointer"
                    onClick={() => setSelectedProduct(prod)}
                  >
                    <div className="absolute inset-0 bg-gradient-to-t from-[#0f0a1c] to-transparent z-10"></div>
                    <img 
                      src={prod.imagen || getProductImage(prod.nombre)} 
                      alt={prod.nombre} 
                      className="max-h-full max-w-full object-contain relative z-20 group-hover:scale-110 transition-transform duration-500"
                    />
                    {prod.stock < 5 && (
                      <span className="absolute top-4 right-4 bg-red-500/20 text-red-400 border border-red-500/30 text-xs font-bold px-3 py-1 rounded-full z-30">
                        Últimos {prod.stock}
                      </span>
                    )}
                  </div>
                  
                  <div className="p-6 flex flex-col flex-grow bg-[#0f0a1c] relative z-20">
                    <p className="text-xs font-mono text-cyan-400 mb-2">{prod.codigo}</p>
                    <h3 
                      className="text-lg font-bold text-white mb-2 leading-tight cursor-pointer hover:text-cyan-400 transition-colors"
                      onClick={() => setSelectedProduct(prod)}
                    >
                      {prod.nombre}
                    </h3>
                    
                    <div className="mt-auto pt-6 flex items-center justify-between">
                      <span className="text-2xl font-black text-white">${prod.precio.toFixed(2)}</span>
                      <Button 
                        onClick={() => addToCart(prod)} 
                        variant="primary" 
                        className="rounded-xl px-4 py-2"
                      >
                        <ShoppingCart className="w-4 h-4 mr-2" /> Agregar
                      </Button>
                    </div>
                  </div>
                </Card>
              ))}
            </div>
          )}
        </div>

        {/* Sliding Cart Panel (Desktop overlay / Mobile slide) */}
        {isCartOpen && (
          <div className="lg:w-[400px] fixed lg:relative inset-y-0 right-0 z-50 bg-[#0f0a1c] lg:bg-transparent lg:border-none border-l border-white/10 w-full shadow-2xl flex flex-col h-full animate-fade-in-up">
            <div className="p-6 border-b border-white/10 flex justify-between items-center bg-[#06030F] lg:bg-transparent lg:px-0">
              <h2 className="text-xl font-black text-white flex items-center uppercase tracking-widest">
                <ShoppingCart className="w-5 h-5 mr-3 text-cyan-400" />
                Tu Carrito
              </h2>
              <button onClick={() => setIsCartOpen(false)} className="text-slate-400 hover:text-white p-2 lg:hidden">
                ✕
              </button>
            </div>

            <div className="flex-1 overflow-y-auto p-6 space-y-4 lg:px-0">
              {cart.length === 0 ? (
                <div className="text-center text-slate-500 py-12 flex flex-col items-center">
                  <PackageSearch className="w-16 h-16 mb-4 opacity-20" />
                  <p>Tu carrito está vacío.</p>
                </div>
              ) : (
                cart.map(item => (
                  <div key={item.id} className="bg-slate-900/50 border border-white/5 p-4 rounded-2xl flex items-center gap-4 group">
                    <div className="w-16 h-16 bg-white/5 rounded-xl p-2 flex-shrink-0">
                      <img src={item.imagen || getProductImage(item.nombre)} alt={item.nombre} className="w-full h-full object-contain" />
                    </div>
                    <div className="flex-1 min-w-0">
                      <h4 className="text-sm font-bold text-white truncate pr-4">{item.nombre}</h4>
                      <p className="text-cyan-400 font-bold mt-1">${item.precio.toFixed(2)}</p>
                      
                      <div className="flex items-center gap-3 mt-3">
                        <div className="flex items-center bg-black/50 rounded-lg border border-white/10">
                          <button onClick={() => updateQty(item.id, -1)} className="p-1.5 text-slate-400 hover:text-white"><Minus className="w-3 h-3" /></button>
                          <span className="text-xs font-bold w-6 text-center text-white">{item.cantidad}</span>
                          <button onClick={() => updateQty(item.id, 1)} className="p-1.5 text-slate-400 hover:text-white"><Plus className="w-3 h-3" /></button>
                        </div>
                        <button onClick={() => removeFromCart(item.id)} className="text-red-500 hover:bg-red-500/10 p-1.5 rounded-lg transition-colors">
                          <Trash2 className="w-4 h-4" />
                        </button>
                      </div>
                    </div>
                  </div>
                ))
              )}
            </div>

            {cart.length > 0 && (
              <div className="p-6 border-t border-white/10 bg-[#06030F] lg:bg-transparent lg:px-0">
                <div className="flex justify-between items-center mb-6">
                  <span className="text-slate-400 font-bold uppercase tracking-widest text-sm">Total</span>
                  <span className="text-3xl font-black text-cyan-400">${cartTotal.toFixed(2)}</span>
                </div>

                {checkoutStatus === 'success' ? (
                  <div className="bg-green-500/10 border border-green-500/20 p-4 rounded-xl text-center">
                    <CheckCircle2 className="w-8 h-8 text-green-400 mx-auto mb-2" />
                    <p className="font-bold text-green-400">¡Pedido Confirmado!</p>
                    <p className="text-xs text-green-200/70 mt-1">Recibirás un correo con los detalles.</p>
                  </div>
                ) : (
                  <div className="space-y-4">
                    {checkoutError && <p className="text-red-400 text-sm font-bold text-center bg-red-500/10 py-2 rounded-lg">{checkoutError}</p>}
                    
                    <Button 
                      onClick={handleCheckout} 
                      variant="primary" 
                      className="w-full py-4 text-base"
                      isLoading={checkoutStatus === 'loading'}
                    >
                      <CreditCard className="w-5 h-5 mr-2" /> Finalizar Compra
                    </Button>
                    
                    <div className="flex items-center justify-center text-xs text-slate-500">
                      <Shield className="w-3 h-3 mr-1" /> Transacción Segura
                    </div>
                  </div>
                )}
              </div>
            )}
          </div>
        )}
      </div>

    </div>
  );
}
