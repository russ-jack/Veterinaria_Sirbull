import React, { useEffect } from 'react';
import { useParams, Link } from 'react-router-dom';
import { Hexagon, ArrowLeft, Clock, Calendar as CalendarIcon, User } from 'lucide-react';
import { blogData } from '../data/blogData';
import Card from '../components/ui/Card';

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
    <div className="min-h-screen bg-[#06030F] font-sans text-slate-300 relative selection:bg-cyan-500 selection:text-white pb-32">
      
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
            <span className="text-xl font-bold tracking-widest text-white uppercase mt-1 hidden sm:block">Volver al Blog</span>
          </Link>
        </div>
      </nav>

      <div className="pt-32 max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 relative z-10 animate-fade-in-up">
        
        <Card variant="default" className="overflow-hidden p-0 border-white/5">
          {/* Post Header Image */}
          <div className="w-full h-80 relative overflow-hidden">
            <div className="absolute inset-0 bg-gradient-to-t from-[#0f0a1c] to-transparent z-10"></div>
            <img src={post.image} alt={post.title} className="w-full h-full object-cover" />
          </div>

          <div className="p-8 md:p-12 relative z-20 bg-[#0f0a1c]">
            {/* Meta Tags */}
            <div className="flex flex-wrap items-center gap-4 text-xs font-bold text-cyan-400 uppercase tracking-widest mb-6">
              <span className="flex items-center"><CalendarIcon className="w-4 h-4 mr-2" /> {post.date}</span>
              <span className="text-slate-700">|</span>
              <span className="flex items-center"><Clock className="w-4 h-4 mr-2" /> {post.readTime}</span>
              <span className="text-slate-700">|</span>
              <span className="flex items-center"><User className="w-4 h-4 mr-2" /> {post.author}</span>
            </div>

            {/* Title */}
            <h1 className="text-4xl md:text-5xl font-extrabold text-white mb-10 leading-tight">
              {post.title}
            </h1>

            {/* Content Formatted for reading */}
            <div className="prose prose-invert prose-lg max-w-none prose-headings:text-white prose-p:text-slate-300 prose-a:text-cyan-400 hover:prose-a:text-cyan-300 prose-strong:text-white prose-ul:text-slate-300">
              <div dangerouslySetInnerHTML={{ __html: post.content }} />
            </div>
            
            {/* Tag / Footer */}
            <div className="mt-12 pt-8 border-t border-white/10 flex justify-between items-center">
              <div className="flex gap-2">
                <span className="bg-white/5 text-slate-300 px-3 py-1 rounded-full text-xs font-bold border border-white/10">Medicina</span>
                <span className="bg-white/5 text-slate-300 px-3 py-1 rounded-full text-xs font-bold border border-white/10">Cuidados</span>
              </div>
            </div>
          </div>
        </Card>

      </div>
    </div>
  );
}
