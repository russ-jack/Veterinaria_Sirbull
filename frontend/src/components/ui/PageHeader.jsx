import React from 'react'
import { motion } from 'framer-motion'

export default function PageHeader({ title, description, actions }) {
  return (
    <motion.div 
      initial={{ opacity: 0, y: -20 }}
      animate={{ opacity: 1, y: 0 }}
      className="flex flex-col md:flex-row md:items-center justify-between gap-4 mb-8"
    >
      <div>
        <h1 className="text-3xl md:text-4xl font-black tracking-tight text-white mb-2">
          {title}
        </h1>
        {description && (
          <p className="text-slate-400 font-mono text-sm max-w-2xl">
            {description}
          </p>
        )}
      </div>
      
      {actions && (
        <div className="flex items-center gap-3">
          {actions}
        </div>
      )}
    </motion.div>
  )
}
