import React from 'react';
import { Link } from 'react-router-dom';
import { Hexagon, ArrowLeft, BookOpen, Clock } from 'lucide-react';
import { blogData } from '../data/blogData';
import Card from '../components/ui/Card';

export default function BlogList() {
  return (
    <div className="min-h-screen bg-[#06030F] font-sans text-slate-300 relative overflow-x-hidden selection:bg-cyan-500 selection:text-white">
      
      {/* Background Deep Effects */}
      <div className="fixed inset-0 pointer-events-none z-0 overflow-hidden">
        <div className="absolute inset-0 bg-grid-white opacity-[0.02]"></div>
        <div className="absolute top-[10%] right-[10%] w-[600px] h-[600px] rounded-full bg-purple-600/10 blur-[150px] mix-blend-screen"></div>
        <div className="absolute bottom-[-10%] left-[10%] w-[500px] h-[500px] rounded-full bg-cyan-600/10 blur-[120px] mix-blend-screen"></div>
      </div>

      {/* Navbar Minimal */}
      <nav className="relative z-50 pt-6 pb-4 border-b border-white/5 bg-[#06030F]/80 backdrop-blur-md">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 flex justify-between items-center h-16">
          <Link to="/" className="flex items-center group cursor-pointer">
            <ArrowLeft className="w-5 h-5 text-slate-400 group-hover:text-cyan-400 mr-4 transition-colors" />
            <Hexagon className="w-8 h-8 text-cyan-400 fill-cyan-400/20 mr-3" />
            <span className="text-xl font-bold tracking-widest text-white uppercase mt-1">SIRBULL PET</span>
          </Link>
          <div className="flex items-center text-sm font-bold text-slate-400 uppercase tracking-widest">
            Portal de Artículos
          </div>
        </div>
      </nav>

      {/* Blog Header */}
      <div className="relative z-10 max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 mt-16 mb-12 animate-fade-in-up">
        <h1 className="text-5xl md:text-7xl font-extrabold tracking-tight text-white leading-[1.1] mb-6 uppercase">
          Blog de <span className="text-transparent bg-clip-text bg-gradient-to-r from-cyan-400 to-blue-500">Salud Animal</span>
        </h1>
        <p className="text-xl text-slate-400 max-w-2xl leading-relaxed">
          Artículos clínicos, guías de cuidado y las últimas noticias en medicina veterinaria para mantener a tu compañero en su mejor estado.
        </p>
      </div>

      {/* Blog Grid */}
      <div className="relative z-10 max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 pb-32">
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-8">
          {blogData.map((post) => (
            <Link to={`/blog/${post.slug}`} key={post.id} className="block group">
              <Card variant="spotlight" className="h-full flex flex-col p-0 overflow-hidden hover:-translate-y-2 transition-transform duration-500">
                <div className="h-56 overflow-hidden relative">
                  <div className="absolute inset-0 bg-gradient-to-t from-[#0f0a1c] to-transparent z-10"></div>
                  <img src={post.image} alt={post.title} className="w-full h-full object-cover group-hover:scale-110 transition-transform duration-700" />
                </div>
                <div className="p-8 flex flex-col flex-grow -mt-10 relative z-20">
                  <div className="flex items-center text-xs font-bold text-cyan-400 uppercase tracking-widest mb-4">
                    <BookOpen className="w-4 h-4 mr-2" /> Blog <span className="mx-3 text-slate-700">|</span> <Clock className="w-4 h-4 mr-2" /> {post.readTime}
                  </div>
                  <h3 className="text-2xl font-bold text-white mb-3 leading-snug group-hover:text-cyan-300 transition-colors">{post.title}</h3>
                  <p className="text-slate-400 text-sm leading-relaxed flex-grow mb-6">
                    {post.shortDesc}
                  </p>
                  <div className="flex items-center text-xs text-slate-500 font-mono">
                    {post.date} • {post.author}
                  </div>
                </div>
              </Card>
            </Link>
          ))}
        </div>
      </div>
    </div>
  );
}
