import React, { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { Hexagon, Calendar, FileText, Lock, PawPrint, ChevronRight, Shield, Stethoscope, Syringe, Microscope, SprayCan, BookOpen, Clock, ArrowRight, Menu, X } from 'lucide-react';
import api from '../api/axiosConfig';
import { blogData } from '../data/blogData';
import { useAuthStore } from '../store/authStore';

// Hardcoded Data for Services and Blog
const servicesData = [
  {
    id: 's1',
    title: 'Consulta Integral',
    type: 'service',
    shortDesc: 'Evaluación médica completa y chequeos preventivos para mascotas de todas las edades.',
    icon: Stethoscope,
    color: 'text-cyan-400',
    shadow: 'drop-shadow-[0_0_15px_rgba(34,211,238,0.4)]',
    fullDesc: 'Nuestro servicio de consulta integral está diseñado para mantener a tu mascota en su estado óptimo. Empleamos protocolos de diagnóstico temprano y medicina preventiva, evaluando más de 20 puntos clave de salud.',
    benefits: [
      'Chequeo físico completo',
      'Evaluación nutricional',
      'Esquema de vacunación personalizado',
      'Detección temprana de patologías'
    ]
  },
  {
    id: 's2',
    title: 'Cirugía Especializada',
    type: 'service',
    shortDesc: 'Procedimientos quirúrgicos avanzados con monitoreo continuo y tecnología de punta.',
    icon: Syringe,
    color: 'text-pink-400',
    shadow: 'drop-shadow-[0_0_15px_rgba(244,114,182,0.4)]',
    fullDesc: 'Quirófano equipado con tecnología de monitorización cardiovascular en tiempo real. Contamos con cirujanos especialistas para procedimientos de tejidos blandos, traumatología y cirugía mínimamente invasiva.',
    benefits: [
      'Anestesia inhalatoria segura',
      'Monitoreo multiparamétrico',
      'Manejo del dolor post-quirúrgico',
      'Área de recuperación aislada'
    ]
  },
  {
    id: 's3',
    title: 'Diagnóstico y Laboratorio',
    type: 'service',
    shortDesc: 'Análisis rápidos y precisos para diagnósticos tempranos y seguimiento de tratamientos.',
    icon: Microscope,
    color: 'text-purple-400',
    shadow: 'drop-shadow-[0_0_15px_rgba(192,132,252,0.4)]',
    fullDesc: 'Laboratorio in-house que nos permite obtener resultados de analíticas en menos de 15 minutos, vital para emergencias. Además de rayos X digitales de alta resolución y ultrasonido.',
    benefits: [
      'Hemogramas y bioquímicas en tiempo real',
      'Radiografía digital de baja radiación',
      'Ecografía abdominal y ecocardiografía',
      'Test rápidos de enfermedades infecciosas'
    ]
  },
  {
    id: 's4',
    title: 'Peluquería y Bienestar',
    type: 'service',
    shortDesc: 'Servicios de aseo, higiene y cuidado de la piel para que tu mascota luzca y se sienta bien.',
    icon: SprayCan,
    color: 'text-blue-400',
    shadow: 'drop-shadow-[0_0_15px_rgba(96,165,250,0.4)]',
    fullDesc: 'Más que un corte de pelo, es una sesión de spa. Utilizamos productos dermatológicos de alta gama específicos para el pH y tipo de pelaje de cada raza, detectando posibles problemas cutáneos durante el proceso.',
    benefits: [
      'Baños terapéuticos y medicados',
      'Corte de raza estandarizado',
      'Limpieza profunda de oídos y glándulas',
      'Corte y limado de uñas sin estrés'
    ]
  }
];

export default function Landing() {
  const [showRegister, setShowRegister] = useState(false);
  const [showMobileMenu, setShowMobileMenu] = useState(false);
  const [selectedItem, setSelectedItem] = useState(null); // Stores the full object of the selected Service or Blog
  const { isAuthenticated, role } = useAuthStore();
  
  const dashboardLink = role === 'Cliente' ? '/portal' : '/dashboard';
  
  return (
    <div className="min-h-screen bg-[#06030F] font-sans text-slate-300 relative overflow-x-hidden selection:bg-cyan-500 selection:text-white">
      
      {/* Background Video (User's custom background) */}
      <video 
        autoPlay 
        loop 
        muted 
        playsInline 
        className="fixed inset-0 w-full h-full object-cover opacity-20 pointer-events-none z-0 mix-blend-screen"
      >
        <source src="/fondo_veterinario.mp4" type="video/mp4" />
      </video>

      {/* Deep Background Effects (Overlays) */}
      <div className="fixed inset-0 pointer-events-none z-0 overflow-hidden">
        {/* Subtle grid */}
        <div className="absolute inset-0 bg-grid-white opacity-[0.02]"></div>
        
        {/* Orbs simulating the dark purple/blue depth in the image */}
        <div className="absolute top-[10%] right-[10%] w-[600px] h-[600px] rounded-full bg-purple-600/20 blur-[150px] mix-blend-screen"></div>
        <div className="absolute bottom-[-10%] left-[10%] w-[500px] h-[500px] rounded-full bg-blue-600/20 blur-[120px] mix-blend-screen"></div>
      </div>

      {/* Navbar */}
      <nav className="relative z-50 pt-6 pb-4">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex justify-between items-center h-16">
            
            {/* Logo */}
            <div className="flex items-center animate-slide-in-left cursor-pointer">
              <div className="relative mr-3">
                {/* Glow behind hexagon */}
                <div className="absolute inset-0 bg-cyan-500 blur-md opacity-40"></div>
                <Hexagon className="relative w-8 h-8 text-cyan-400 fill-cyan-400/20" />
              </div>
              <span className="text-xl font-bold tracking-widest text-white uppercase mt-1">SIRBULL PET</span>
            </div>
            
            {/* Links & CTA */}
            <div className="hidden md:flex items-center space-x-8 animate-fade-in-up">
              <a href="#servicios" className="text-sm font-medium text-slate-300 hover:text-white transition-colors">Servicios</a>
              <Link to="/blog" className="text-sm font-medium text-slate-300 hover:text-white transition-colors">Blog</Link>
              <Link to="/tienda" className="text-sm font-medium text-slate-300 hover:text-white transition-colors">Tienda</Link>
              <a href="#nosotros" className="text-sm font-medium text-slate-300 hover:text-white transition-colors">Sobre Nosotros</a>
              {isAuthenticated ? (
                <Link to={dashboardLink} className="text-sm font-medium text-cyan-400 hover:text-cyan-300 transition-colors">
                  Ir al Panel
                </Link>
              ) : (
                <Link to="/login" className="text-sm font-medium text-slate-300 hover:text-white transition-colors">
                  Iniciar Sesión
                </Link>
              )}
              <button onClick={() => setShowRegister(true)} className="px-5 py-2 rounded-full bg-white text-slate-900 font-bold text-sm shadow-[0_0_15px_rgba(255,255,255,0.2)] hover:shadow-[0_0_25px_rgba(255,255,255,0.4)] transition-all hover:scale-105">
                Registro de Cliente
              </button>
            </div>
            
            {/* Mobile Menu Button */}
            <div className="md:hidden flex items-center">
              <button 
                onClick={() => setShowMobileMenu(true)}
                className="p-2 rounded-lg bg-white/5 border border-white/10 text-white hover:bg-white/10 transition-colors"
              >
                <Menu className="w-6 h-6" />
              </button>
            </div>
          </div>
        </div>
      </nav>

      {/* Mobile Menu Overlay */}
      {showMobileMenu && (
        <div className="fixed inset-0 z-[200] bg-[#06030F]/95 backdrop-blur-xl flex flex-col animate-fade-in">
          <div className="flex justify-between items-center p-6 border-b border-white/10">
            <div className="flex items-center">
              <Hexagon className="w-8 h-8 text-cyan-400 mr-2" />
              <span className="text-xl font-bold tracking-widest text-white uppercase mt-1">MENÚ</span>
            </div>
            <button 
              onClick={() => setShowMobileMenu(false)}
              className="p-2 rounded-full bg-white/5 border border-white/10 text-slate-400 hover:text-white transition-colors"
            >
              <X className="w-6 h-6" />
            </button>
          </div>
          
          <div className="flex flex-col p-8 space-y-6 flex-grow overflow-y-auto">
            <a href="#servicios" onClick={() => setShowMobileMenu(false)} className="text-xl font-bold text-slate-300 hover:text-white border-b border-white/5 pb-4">Servicios</a>
            <Link to="/blog" className="text-xl font-bold text-slate-300 hover:text-white border-b border-white/5 pb-4">Blog</Link>
            <Link to="/tienda" className="text-xl font-bold text-cyan-400 hover:text-cyan-300 border-b border-cyan-500/20 pb-4">Tienda</Link>
            <a href="#nosotros" onClick={() => setShowMobileMenu(false)} className="text-xl font-bold text-slate-300 hover:text-white border-b border-white/5 pb-4">Sobre Nosotros</a>
            
            <div className="pt-8 space-y-4">
              {isAuthenticated ? (
                <Link to={dashboardLink} className="w-full flex justify-center py-4 rounded-xl bg-slate-900 border border-cyan-500/30 text-cyan-400 font-bold">
                  Ir al Panel
                </Link>
              ) : (
                <Link to="/login" className="w-full flex justify-center py-4 rounded-xl bg-slate-900 border border-white/10 text-white font-bold">
                  Iniciar Sesión
                </Link>
              )}
              
              <button 
                onClick={() => {
                  setShowMobileMenu(false);
                  setShowRegister(true);
                }} 
                className="w-full py-4 rounded-xl bg-cyan-500 text-slate-900 font-extrabold shadow-[0_0_20px_rgba(34,211,238,0.3)]"
              >
                Registro de Cliente
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Hero Section */}
      <div className="relative z-10 max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 mt-12 lg:mt-24 mb-32">
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-12 items-center">
          
          {/* Left Column: Copy & Buttons */}
          <div className="lg:col-span-7 animate-fade-in-up">
            <h1 className="text-5xl md:text-7xl font-extrabold tracking-tight text-white leading-[1.1] mb-4">
              El futuro de la <br />
              <span className="text-transparent bg-clip-text bg-gradient-to-r from-cyan-400 via-teal-300 to-cyan-500 drop-shadow-[0_0_15px_rgba(34,211,238,0.3)]">salud animal.</span>
            </h1>
            
            <h2 className="text-xl md:text-2xl font-bold text-white mb-4">
              Plataforma integral para clínicas locales de vanguardia.
            </h2>
            
            <p className="text-slate-300/80 text-lg max-w-xl mb-12 leading-relaxed">
              Sirbull Pet es un sistema unificado para su clínica veterinaria. Gestione citas, monitoree signos vitales y conecte con los dueños a través de una interfaz diseñada con velocidad y claridad.
            </p>
            
            {/* Action Buttons Row */}
            <div className="flex flex-wrap gap-4 items-center">
              
              {/* Button 1: Programar Cita */}
              <button 
                onClick={() => setShowRegister(true)}
                className="flex items-center px-6 py-3 rounded-full bg-gradient-to-r from-blue-600/40 to-blue-900/40 border border-cyan-400 text-white hover:brightness-110 transition-all shadow-[0_0_20px_rgba(34,211,238,0.15)] group"
              >
                <div className="flex items-center">
                  <Calendar className="w-6 h-6 mr-3 text-cyan-300" />
                  <div className="text-left leading-tight mr-4">
                    <span className="block font-bold text-[13px] tracking-wide">Programar</span>
                    <span className="block font-bold text-[13px] tracking-wide">Cita</span>
                  </div>
                </div>
                <ChevronRight className="w-5 h-5 text-white group-hover:translate-x-1 transition-transform" />
              </button>

              {/* Button 2: Consultar Historial */}
              <Link 
                to="/login"
                className="flex items-center px-6 py-3 rounded-full bg-slate-900/60 border border-cyan-500/40 text-white hover:bg-slate-800 transition-all backdrop-blur-md shadow-[0_0_15px_rgba(0,0,0,0.5)] group"
              >
                <div className="flex items-center">
                  <FileText className="w-6 h-6 mr-3 text-cyan-400 opacity-80" />
                  <div className="text-left leading-tight mr-4">
                    <span className="block font-bold text-[13px] tracking-wide text-slate-200">Consultar</span>
                    <span className="block font-bold text-[13px] tracking-wide text-slate-200">Historial</span>
                  </div>
                </div>
                <Lock className="w-4 h-4 text-slate-400" />
              </Link>

              {/* Button 3: Registrar Mascota */}
              <button 
                onClick={() => setShowRegister(true)}
                className="flex items-center px-6 py-3 rounded-full bg-white/5 border border-white/10 text-white hover:bg-white/10 transition-all backdrop-blur-sm"
              >
                <PawPrint className="w-6 h-6 mr-3 text-slate-400" />
                <div className="text-left leading-tight">
                  <span className="block font-bold text-[13px] tracking-wide text-slate-300">Registrar Nueva</span>
                  <span className="block font-bold text-[13px] tracking-wide text-slate-300">Mascota</span>
                </div>
              </button>
              
            </div>
          </div>

          {/* Right Column: 3D SVG Asset */}
          <div className="lg:col-span-5 relative flex justify-center items-center h-[500px]">
            {/* Core glowing orb behind the 3D model */}
            <div className="absolute w-[300px] h-[300px] bg-cyan-500/20 rounded-full blur-[80px] animate-pulse-soft"></div>
            
            {/* 3D SVG Composite (Simulating the Caduceus with Paw) */}
            <div className="relative animate-float z-10 preserve-3d w-full h-full flex items-center justify-center">
              <svg width="400" height="500" viewBox="0 0 400 500" fill="none" xmlns="http://www.w3.org/2000/svg" className="drop-shadow-[0_20px_40px_rgba(34,211,238,0.4)]">
                <defs>
                  {/* Metallic Silver Gradient */}
                  <linearGradient id="silver-metal" x1="0%" y1="0%" x2="100%" y2="100%">
                    <stop offset="0%" stopColor="#f8fafc" />
                    <stop offset="20%" stopColor="#94a3b8" />
                    <stop offset="50%" stopColor="#e2e8f0" />
                    <stop offset="80%" stopColor="#64748b" />
                    <stop offset="100%" stopColor="#cbd5e1" />
                  </linearGradient>
                  
                  {/* Glowing Cyan Gradient */}
                  <linearGradient id="cyan-glow" x1="0%" y1="0%" x2="100%" y2="100%">
                    <stop offset="0%" stopColor="#67e8f9" />
                    <stop offset="50%" stopColor="#06b6d4" />
                    <stop offset="100%" stopColor="#0891b2" />
                  </linearGradient>

                  {/* Drop Shadow Filter for 3D depth */}
                  <filter id="shadow-3d" x="-20%" y="-20%" width="140%" height="140%">
                    <feDropShadow dx="10" dy="15" stdDeviation="10" floodColor="#000000" floodOpacity="0.6"/>
                    <feDropShadow dx="-5" dy="-5" stdDeviation="5" floodColor="#ffffff" floodOpacity="0.3"/>
                  </filter>
                  
                  {/* Intense Cyan Glow Filter */}
                  <filter id="intense-glow" x="-50%" y="-50%" width="200%" height="200%">
                    <feGaussianBlur stdDeviation="8" result="blur" />
                    <feMerge>
                      <feMergeNode in="blur"/>
                      <feMergeNode in="SourceGraphic"/>
                    </feMerge>
                  </filter>
                </defs>

                <g filter="url(#shadow-3d)">
                  {/* Central Staff */}
                  <rect x="185" y="150" width="30" height="300" rx="15" fill="url(#silver-metal)" />
                  
                  {/* Top Paw Print Background Base */}
                  <circle cx="200" cy="120" r="70" fill="url(#silver-metal)" />
                  
                  {/* Paw Print Glowing Pads */}
                  <g filter="url(#intense-glow)">
                    {/* Main Pad */}
                    <path d="M200 150 C 180 150, 160 130, 170 100 C 180 80, 220 80, 230 100 C 240 130, 220 150, 200 150 Z" fill="url(#cyan-glow)" />
                    {/* Toes */}
                    <ellipse cx="150" cy="80" rx="15" ry="25" fill="url(#cyan-glow)" transform="rotate(-30 150 80)" />
                    <ellipse cx="180" cy="50" rx="15" ry="25" fill="url(#cyan-glow)" transform="rotate(-10 180 50)" />
                    <ellipse cx="220" cy="50" rx="15" ry="25" fill="url(#cyan-glow)" transform="rotate(10 220 50)" />
                    <ellipse cx="250" cy="80" rx="15" ry="25" fill="url(#cyan-glow)" transform="rotate(30 250 80)" />
                  </g>

                  {/* Metallic Wings (Left) */}
                  <path d="M120 140 Q 60 140 40 180 Q 80 160 130 170 Z" fill="url(#silver-metal)" />
                  <path d="M125 155 Q 50 160 30 200 Q 70 180 130 185 Z" fill="url(#silver-metal)" />
                  
                  {/* Metallic Wings (Right) */}
                  <path d="M280 140 Q 340 140 360 180 Q 320 160 270 170 Z" fill="url(#silver-metal)" />
                  <path d="M275 155 Q 350 160 370 200 Q 330 180 270 185 Z" fill="url(#silver-metal)" />

                  {/* Entwined DNA/Snakes (Abstract 3D Ribbons) */}
                  <path d="M185 200 C 120 230, 120 270, 185 300 C 250 330, 250 370, 185 400" fill="none" stroke="url(#silver-metal)" strokeWidth="15" strokeLinecap="round" />
                  <path d="M215 200 C 280 230, 280 270, 215 300 C 150 330, 150 370, 215 400" fill="none" stroke="url(#cyan-glow)" strokeWidth="10" strokeLinecap="round" filter="url(#intense-glow)" />
                  
                  {/* Overlay staff segments to create 3D intertwine effect */}
                  <rect x="185" y="240" width="30" height="20" fill="url(#silver-metal)" />
                  <rect x="185" y="340" width="30" height="20" fill="url(#silver-metal)" />
                </g>
              </svg>
            </div>
          </div>
          
        </div>
      </div>

      {/* Solid White Banner: Pacientes Destacados */}
      <div className="bg-white w-full py-10 relative z-20 shadow-[0_-20px_50px_rgba(0,0,0,0.5)]">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <h3 className="text-center text-xl font-extrabold text-slate-900 mb-8 tracking-tight">Pacientes Destacados</h3>
          
          <div className="flex flex-wrap justify-center gap-4">
            {/* Dog/Pet Images Row */}
            <div className="w-24 h-24 rounded-2xl overflow-hidden shadow-md border border-gray-100 hover:-translate-y-1 transition-transform cursor-pointer">
              <img src="https://images.unsplash.com/photo-1543466835-00a7907e9de1?auto=format&fit=crop&q=80&w=200&h=200" alt="Dog 1" className="w-full h-full object-cover" />
            </div>
            <div className="w-24 h-24 rounded-2xl overflow-hidden shadow-md border border-gray-100 hover:-translate-y-1 transition-transform cursor-pointer">
              <img src="https://images.unsplash.com/photo-1583511655857-d19b40a7a54e?auto=format&fit=crop&q=80&w=200&h=200" alt="Dog 2" className="w-full h-full object-cover" />
            </div>
            <div className="w-24 h-24 rounded-2xl overflow-hidden shadow-md border border-gray-100 hover:-translate-y-1 transition-transform cursor-pointer hidden sm:block">
              <img src="https://images.unsplash.com/photo-1537151608804-ea2d15a4d467?auto=format&fit=crop&q=80&w=200&h=200" alt="Dog 3" className="w-full h-full object-cover" />
            </div>
            <div className="w-24 h-24 rounded-2xl overflow-hidden shadow-md border border-gray-100 hover:-translate-y-1 transition-transform cursor-pointer hidden md:block">
              <img src="https://images.unsplash.com/photo-1517849845537-4d257902454a?auto=format&fit=crop&q=80&w=200&h=200" alt="Dog 4" className="w-full h-full object-cover" />
            </div>
            <div className="w-24 h-24 rounded-2xl overflow-hidden shadow-md border border-gray-100 hover:-translate-y-1 transition-transform cursor-pointer hidden lg:block">
              <img src="https://images.unsplash.com/photo-1505628346881-b72b27e84530?auto=format&fit=crop&q=80&w=200&h=200" alt="Dog 5" className="w-full h-full object-cover" />
            </div>
            <div className="w-24 h-24 rounded-2xl overflow-hidden shadow-md border border-gray-100 hover:-translate-y-1 transition-transform cursor-pointer hidden lg:block">
              <img src="https://images.unsplash.com/photo-1518020382113-a7e8fc38eac9?auto=format&fit=crop&q=80&w=200&h=200" alt="Pug" className="w-full h-full object-cover" />
            </div>
            <div className="w-24 h-24 rounded-2xl overflow-hidden shadow-md border border-gray-100 hover:-translate-y-1 transition-transform cursor-pointer hidden xl:block">
              <img src="https://images.unsplash.com/photo-1552053831-71594a27632d?auto=format&fit=crop&q=80&w=200&h=200" alt="Dog 6" className="w-full h-full object-cover" />
            </div>
          </div>
        </div>
      </div>

      {/* Services Section */}
      <div id="servicios" className="relative z-10 bg-[#06030F] pt-24 pb-12 border-t border-white/5">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <h2 className="text-center text-3xl md:text-5xl font-extrabold tracking-tighter text-transparent bg-clip-text bg-gradient-to-r from-cyan-400 to-blue-600 uppercase mb-16 drop-shadow-[0_0_15px_rgba(34,211,238,0.2)]">
            Nuestros Servicios de Vanguardia
          </h2>
          
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            {servicesData.map((service) => {
              const Icon = service.icon;
              return (
                <div 
                  key={service.id} 
                  onClick={() => setSelectedItem(service)}
                  className="bg-[#0f0a1c]/80 backdrop-blur-xl border-t border-l border-white/10 border-r border-b border-black rounded-2xl shadow-[0_10px_40px_rgba(34,211,238,0.02)] p-8 flex items-start group hover:border-cyan-500/50 hover:bg-[#0f0a1c] transition-all duration-300 cursor-pointer"
                >
                  <div className="flex-shrink-0 mr-6">
                    <Icon className={`w-12 h-12 ${service.color} group-hover:scale-110 transition-transform ${service.shadow}`} strokeWidth={1.5} />
                  </div>
                  <div>
                    <h3 className="text-xl font-bold text-white mb-2 group-hover:text-cyan-400 transition-colors">{service.title}</h3>
                    <p className="text-slate-400 text-sm leading-relaxed mb-4">
                      {service.shortDesc}
                    </p>
                    <span className="text-xs font-bold text-cyan-500 uppercase tracking-widest flex items-center group-hover:translate-x-2 transition-transform">
                      Ver Detalles <ArrowRight className="w-3 h-3 ml-1" />
                    </span>
                  </div>
                </div>
              )
            })}
          </div>
        </div>
      </div>

      {/* Blog Section */}
      <div id="blog" className="relative z-10 bg-[#06030F] pt-12 pb-32">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex justify-between items-end mb-16">
            <h2 className="text-3xl md:text-5xl font-extrabold tracking-tighter text-white uppercase">
              Últimos Artículos
            </h2>
            <Link to="/blog" className="hidden md:flex items-center text-cyan-400 hover:text-cyan-300 font-bold transition-colors">
              Ver todo el blog <ArrowRight className="w-5 h-5 ml-2" />
            </Link>
          </div>
          
          <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
            {blogData.slice(0,3).map((post) => (
              <Link 
                to={`/blog/${post.slug}`}
                key={post.id}
                className="bg-[#0f0a1c] border border-white/5 rounded-2xl overflow-hidden shadow-xl group hover:border-cyan-500/30 hover:-translate-y-2 transition-all duration-300 cursor-pointer flex flex-col"
              >
                <div className="h-48 overflow-hidden relative">
                  <div className="absolute inset-0 bg-gradient-to-t from-[#0f0a1c] to-transparent z-10"></div>
                  <img src={post.image} alt={post.title} className="w-full h-full object-cover group-hover:scale-110 transition-transform duration-700" />
                </div>
                <div className="p-6 flex flex-col flex-grow">
                  <div className="flex items-center text-xs font-bold text-cyan-500 uppercase tracking-widest mb-3">
                    <BookOpen className="w-3 h-3 mr-1" /> Blog <span className="mx-2 text-slate-700">|</span> <Clock className="w-3 h-3 mr-1" /> {post.readTime}
                  </div>
                  <h3 className="text-lg font-bold text-white mb-2 leading-tight">{post.title}</h3>
                  <p className="text-slate-400 text-sm leading-relaxed flex-grow">
                    {post.shortDesc}
                  </p>
                </div>
              </Link>
            ))}
          </div>
          <div className="mt-8 text-center md:hidden">
            <Link to="/blog" className="inline-flex items-center text-cyan-400 hover:text-cyan-300 font-bold transition-colors">
              Ver todo el blog <ArrowRight className="w-5 h-5 ml-2" />
            </Link>
          </div>
        </div>
      </div>

      {/* Testimonials & Footer */}
      <div id="nosotros" className="relative z-20 bg-white">
        <div className="max-w-7xl mx-auto flex flex-col md:flex-row">
          <div className="w-full md:w-1/2">
            <img src="https://images.unsplash.com/photo-1576201836106-db1758fd1c97?auto=format&fit=crop&q=80&w=800" alt="Veterinarian with client" className="w-full h-full object-cover min-h-[400px]" />
          </div>
          <div className="w-full md:w-1/2 p-12 md:p-24 flex flex-col justify-center bg-gradient-to-br from-white to-slate-50">
            <h3 className="text-3xl font-black text-slate-900 mb-8 uppercase tracking-tighter">Testimonios de Clientes</h3>
            <blockquote className="text-xl italic text-slate-600 mb-6 border-l-4 border-cyan-500 pl-6">
              "¡Excelente servicio! Sirbull Pet ha facilitado la gestión de la salud de mi perro. Rápido y confiable."
            </blockquote>
            <p className="font-bold text-slate-900">- María Gómez</p>
          </div>
        </div>
        
        {/* Footer */}
        <footer className="bg-[#030108] py-8 text-center border-t border-cyan-900/30">
          <p className="text-slate-500 text-sm">
            © 2024 SIRBULL PET - Todos los derechos reservados. - <a href="#" className="text-cyan-600 hover:text-cyan-400 transition-colors">Política de Privacidad</a>
          </p>
        </footer>
      </div>

      {/* Registration Modal */}
      {showRegister && <RegisterModal onClose={() => setShowRegister(false)} />}
      
      {/* Expandable Info Modal (Phase 15) */}
      {selectedItem && <ExpandableModal item={selectedItem} onClose={() => setSelectedItem(null)} />}
    </div>
  );
}

// Reusable Expandable Modal for Services and Blog
function ExpandableModal({ item, onClose }) {
  if (!item) return null;
  const isService = item.type === 'service';
  const Icon = item.icon || null;

  return (
    <div className="fixed inset-0 z-[100] flex items-center justify-center p-4 sm:p-6">
      {/* Backdrop */}
      <div 
        className="absolute inset-0 bg-slate-900/60 backdrop-blur-md animate-fade-in-up" 
        style={{ animationDuration: '0.3s' }}
        onClick={onClose}
      ></div>

      {/* Card Content */}
      <div className="relative w-full max-w-2xl bg-[#0f0a1c] border border-cyan-500/30 rounded-3xl shadow-[0_0_50px_rgba(0,0,0,0.8)] overflow-hidden animate-modal-bounce z-10 flex flex-col max-h-[90vh]">
        
        {/* Close button */}
        <button 
          onClick={onClose}
          className="absolute top-4 right-4 w-10 h-10 bg-black/50 hover:bg-white/10 rounded-full flex items-center justify-center text-slate-400 hover:text-white transition-colors z-20 backdrop-blur-sm"
        >
          &times;
        </button>

        {isService ? (
          /* Service Modal Content */
          <div className="p-8 sm:p-12 overflow-y-auto">
            <div className="flex items-center mb-6">
              <div className="w-16 h-16 rounded-2xl bg-white/5 border border-white/10 flex items-center justify-center mr-6 shadow-inner">
                <Icon className={`w-8 h-8 ${item.color}`} strokeWidth={2} />
              </div>
              <h2 className="text-3xl font-extrabold text-white tracking-tight">{item.title}</h2>
            </div>
            
            <p className="text-lg text-slate-300 leading-relaxed mb-8">
              {item.fullDesc}
            </p>

            <h4 className="text-xs font-bold text-cyan-500 uppercase tracking-widest mb-4">Beneficios Incluidos</h4>
            <ul className="space-y-3 mb-10">
              {item.benefits.map((benefit, i) => (
                <li key={i} className="flex items-center text-slate-400">
                  <Shield className="w-4 h-4 text-cyan-400 mr-3 flex-shrink-0" />
                  {benefit}
                </li>
              ))}
            </ul>

            <button onClick={onClose} className="w-full py-4 rounded-xl bg-cyan-500 text-slate-900 font-bold hover:bg-cyan-400 transition-colors shadow-[0_0_20px_rgba(34,211,238,0.3)]">
              Cerrar y Programar Cita
            </button>
          </div>
        ) : (
          /* Blog Modal Content */
          <div className="flex flex-col h-full">
            <div className="h-64 sm:h-80 w-full relative flex-shrink-0">
              <div className="absolute inset-0 bg-gradient-to-t from-[#0f0a1c] to-transparent z-10"></div>
              <img src={item.image} alt={item.title} className="w-full h-full object-cover" />
            </div>
            <div className="p-8 sm:p-12 -mt-20 relative z-20 overflow-y-auto">
              <div className="flex items-center text-xs font-bold text-cyan-500 uppercase tracking-widest mb-3 bg-black/50 w-fit px-3 py-1 rounded-full backdrop-blur-md border border-white/10">
                <BookOpen className="w-3 h-3 mr-1" /> Artículo <span className="mx-2 text-slate-700">|</span> <Clock className="w-3 h-3 mr-1" /> {item.readTime}
              </div>
              <h2 className="text-3xl font-extrabold text-white tracking-tight mb-6 leading-tight">{item.title}</h2>
              <div className="text-slate-300 leading-relaxed whitespace-pre-wrap">
                {item.fullDesc}
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}

// Modal component updated for dark mode
function RegisterModal({ onClose }) {
  const [formData, setFormData] = useState({ username: '', password: '', dni: '', nombre: '', telefono: '', email: '' });
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const navigate = useNavigate();

  const handleSubmit = async (e) => {
    e.preventDefault();
    setLoading(true);
    setError('');
    try {
      await api.post('/api/registro-cliente', formData);
      alert('Registro completado. Bienvenido a Sirbull.');
      onClose();
      navigate('/login');
    } catch (err) {
      setError(err.response?.data?.detail || 'Error en el sistema');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="fixed inset-0 bg-slate-900/60 backdrop-blur-md z-[100] flex items-center justify-center p-4">
      <div className="bg-[#0f0a1c] border border-cyan-500/20 rounded-3xl shadow-[0_0_50px_rgba(0,0,0,0.8)] w-full max-w-lg overflow-hidden animate-modal-bounce">
        <div className="px-6 py-5 border-b border-white/5 flex justify-between items-center bg-white/5">
          <h2 className="text-xl font-bold text-white flex items-center tracking-tight">
            <Shield className="w-5 h-5 text-cyan-400 mr-2"/> Registro de Cliente
          </h2>
          <button onClick={onClose} className="text-slate-500 hover:text-white transition-colors w-8 h-8 flex items-center justify-center rounded-full hover:bg-white/10">&times;</button>
        </div>
        <div className="p-6">
          <form onSubmit={handleSubmit} className="space-y-4">
            <div className="grid grid-cols-2 gap-4">
              <div className="col-span-2">
                <label className="block text-xs font-bold text-slate-400 uppercase tracking-widest mb-1">Nombre Completo</label>
                <input required type="text" className="w-full bg-black/50 border border-white/10 rounded-xl px-4 py-3 text-white focus:ring-1 focus:ring-cyan-500 focus:border-cyan-500 outline-none transition-all" value={formData.nombre} onChange={e => setFormData({...formData, nombre: e.target.value})} />
              </div>
              <div>
                <label className="block text-xs font-bold text-slate-400 uppercase tracking-widest mb-1">DNI / ID</label>
                <input required type="text" className="w-full bg-black/50 border border-white/10 rounded-xl px-4 py-3 text-white focus:ring-1 focus:ring-cyan-500 focus:border-cyan-500 outline-none transition-all" value={formData.dni} onChange={e => setFormData({...formData, dni: e.target.value})} />
              </div>
              <div>
                <label className="block text-xs font-bold text-slate-400 uppercase tracking-widest mb-1">Teléfono</label>
                <input required type="text" className="w-full bg-black/50 border border-white/10 rounded-xl px-4 py-3 text-white focus:ring-1 focus:ring-cyan-500 focus:border-cyan-500 outline-none transition-all" value={formData.telefono} onChange={e => setFormData({...formData, telefono: e.target.value})} />
              </div>
              <div className="col-span-2">
                <label className="block text-xs font-bold text-slate-400 uppercase tracking-widest mb-1">Email</label>
                <input required type="email" className="w-full bg-black/50 border border-white/10 rounded-xl px-4 py-3 text-white focus:ring-1 focus:ring-cyan-500 focus:border-cyan-500 outline-none transition-all" value={formData.email} onChange={e => setFormData({...formData, email: e.target.value})} />
              </div>
            </div>
            
            <div className="border-t border-white/5 pt-5 mt-5">
              <h3 className="text-xs font-bold text-cyan-500 uppercase tracking-widest mb-4">Credenciales de Acceso</h3>
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="block text-xs font-bold text-slate-400 uppercase tracking-widest mb-1">Usuario</label>
                  <input required type="text" className="w-full bg-black/50 border border-white/10 rounded-xl px-4 py-3 text-white focus:ring-1 focus:ring-cyan-500 focus:border-cyan-500 outline-none transition-all" value={formData.username} onChange={e => setFormData({...formData, username: e.target.value})} />
                </div>
                <div>
                  <label className="block text-xs font-bold text-slate-400 uppercase tracking-widest mb-1">Contraseña</label>
                  <input required type="password" className="w-full bg-black/50 border border-white/10 rounded-xl px-4 py-3 text-white focus:ring-1 focus:ring-cyan-500 focus:border-cyan-500 outline-none transition-all" value={formData.password} onChange={e => setFormData({...formData, password: e.target.value})} />
                </div>
              </div>
            </div>

            {error && <div className="p-3 rounded-lg bg-red-500/10 text-red-400 text-sm font-medium border border-red-500/20">{error}</div>}

            <div className="flex justify-end space-x-3 pt-6">
              <button type="button" onClick={onClose} className="px-6 py-2 rounded-xl text-slate-400 font-bold hover:text-white transition-colors">Cancelar</button>
              <button type="submit" disabled={loading} className="px-6 py-2 rounded-xl bg-cyan-500 text-slate-900 font-bold hover:bg-cyan-400 transition-colors shadow-[0_0_20px_rgba(34,211,238,0.3)]">
                {loading ? 'Procesando...' : 'Registrar'}
              </button>
            </div>
          </form>
        </div>
      </div>
    </div>
  );
}
