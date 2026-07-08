import React, { useRef, useState } from 'react'
import { motion } from 'framer-motion'

export default function Card({ 
  children, 
  variant = 'default', 
  className = '', 
  ...props 
}) {
  const cardRef = useRef(null)
  const [mousePosition, setMousePosition] = useState({ x: 0, y: 0 })
  const [isHovering, setIsHovering] = useState(false)

  const handleMouseMove = (e) => {
    if (!cardRef.current) return
    const rect = cardRef.current.getBoundingClientRect()
    setMousePosition({
      x: e.clientX - rect.left,
      y: e.clientY - rect.top,
    })
  }

  const baseStyles = "rounded-3xl border relative overflow-hidden"
  
  const variants = {
    default: "bg-[#0f0a1c]/80 border-cyan-500/20 shadow-[0_0_50px_rgba(0,0,0,0.5)] backdrop-blur-md",
    bento: "bg-black/40 border-white/10 hover:border-cyan-500/30 transition-colors duration-500",
    spotlight: "bg-[#0f0a1c] border-white/5",
  }

  return (
    <motion.div
      ref={cardRef}
      onMouseMove={handleMouseMove}
      onMouseEnter={() => setIsHovering(true)}
      onMouseLeave={() => setIsHovering(false)}
      className={`${baseStyles} ${variants[variant]} ${className}`}
      {...props}
    >
      {variant === 'spotlight' && isHovering && (
        <div
          className="pointer-events-none absolute -inset-px rounded-3xl opacity-0 transition duration-300"
          style={{
            opacity: isHovering ? 1 : 0,
            background: `radial-gradient(600px circle at ${mousePosition.x}px ${mousePosition.y}px, rgba(34,211,238,0.1), transparent 40%)`,
          }}
        />
      )}
      <div className="relative z-10 h-full w-full">
        {children}
      </div>
    </motion.div>
  )
}
