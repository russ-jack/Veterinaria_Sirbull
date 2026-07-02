import React, { useEffect } from 'react';
import { useParams, Link } from 'react-router-dom';
import { Hexagon, ArrowLeft, Clock, Calendar as CalendarIcon, User } from 'lucide-react';
import { blogData } from '../data/blogData';

export default function BlogPost() {
  const { slug } = useParams();
  const post = blogData.find(p => p.slug === slug);

  // Scroll to top on load
  useEffect(() => {
    window.scrollTo(0, 0);
  }, []);

  if (!post) {
    return (
      <div className="min-h-screen bg-[#06030F] flex items-center justify-center text-white font-sans">
        <div className="text-center">
          <h1 className="text-4xl font-bold mb-4">Artículo no encontrado</h1>
          <Link to="/blog" className="text-cyan-500 hover:text-cyan-400">Volver al Blog</Link>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-[#06030F] font-sans text-slate-300 relative selection:bg-cyan-500 selection:text-white">
      
      {/* Background Deep Effects */}
      <div className="fixed inset-0 pointer-events-none z-0 overflow-hidden">
        <div className="absolute inset-0 bg-grid-white opacity-[0.02]"></div>
        <div className="absolute top-[20%] left-[20%] w-[600px] h-[600px] rounded-full bg-cyan-600/5 blur-[150px] mix-blend-screen"></div>
      </div>

      {/* Navbar Minimal */}
      <nav className="fixed w-full z-50 pt-6 pb-4 border-b border-white/5 bg-[#06030F]/80 backdrop-blur-md">
        <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 flex justify-between items-center h-16">
          <Link to="/blog" className="flex items-center group cursor-pointer">
            <ArrowLeft className="w-5 h-5 text-slate-400 group-hover:text-cyan-400 mr-4 transition-colors" />
            <Hexagon className="w-8 h-8 text-cyan-400 fill-cyan-400/20 mr-3" />
            <span className="text-xl font-bold tracking-widest text-white uppercase mt-1 hidden sm:block">Blog</span>
          </Link>
        </div>
      </nav>

      <div className="pt-32 pb-32">
        <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 relative z-10 animate-fade-in-up">
          
          {/* Post Header */}
          <div className="mb-12">
            <div className="flex flex-wrap items-center gap-6 text-xs font-bold text-cyan-500 uppercase tracking-widest mb-8">
              <span className="flex items-center bg-cyan-900/30 px-3 py-1 rounded-full border border-cyan-500/20">
                <Clock className="w-4 h-4 mr-2" /> {post.readTime}
              </span>
              <span className="flex items-center text-slate-400">
                <CalendarIcon className="w-4 h-4 mr-2" /> {post.date}
              </span>
              <span className="flex items-center text-slate-400">
                <User className="w-4 h-4 mr-2" /> {post.author}
              </span>
            </div>
            
            <h1 className="text-4xl md:text-6xl font-extrabold tracking-tight text-white leading-[1.1] mb-8">
              {post.title}
            </h1>
          </div>

          {/* Hero Image */}
          <div className="w-full h-[400px] md:h-[500px] rounded-3xl overflow-hidden shadow-2xl mb-16 border border-white/10 relative">
            <img src={post.image} alt={post.title} className="w-full h-full object-cover" />
            <div className="absolute inset-0 bg-gradient-to-t from-[#06030F] via-transparent to-transparent"></div>
          </div>

          {/* Post Content */}
          <div className="prose prose-invert prose-lg max-w-none prose-p:text-slate-300 prose-p:leading-relaxed prose-h2:text-white prose-h2:text-3xl prose-h2:font-bold prose-h2:mt-12 prose-h2:mb-6 prose-a:text-cyan-400 hover:prose-a:text-cyan-300">
            {/* Since it's plain text with newlines, we'll split and map or render directly */}
            {post.fullDesc.split('\n\n').map((paragraph, index) => (
              <p key={index} className="mb-8">{paragraph}</p>
            ))}
          </div>

          {/* Call to action */}
          <div className="mt-20 p-8 rounded-3xl bg-[#0f0a1c] border border-cyan-500/30 flex flex-col sm:flex-row items-center justify-between shadow-[0_0_40px_rgba(34,211,238,0.1)]">
            <div className="mb-6 sm:mb-0">
              <h3 className="text-2xl font-bold text-white mb-2">¿Necesitas revisión profesional?</h3>
              <p className="text-slate-400">Agenda una consulta en Sirbull Pet Clinic hoy mismo.</p>
            </div>
            <Link to="/" className="px-8 py-4 rounded-xl bg-cyan-500 text-slate-900 font-bold hover:bg-cyan-400 transition-colors shadow-[0_0_20px_rgba(34,211,238,0.3)] text-center w-full sm:w-auto">
              Volver a Inicio
            </Link>
          </div>

        </div>
      </div>
    </div>
  );
}
