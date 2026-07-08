import React, { forwardRef } from 'react'

const Input = forwardRef(({ 
  label, 
  error, 
  className = '', 
  containerClassName = '',
  icon: Icon,
  ...props 
}, ref) => {
  return (
    <div className={`${containerClassName}`}>
      {label && (
        <label className="block text-xs font-bold text-slate-400 uppercase tracking-widest mb-2">
          {label}
        </label>
      )}
      <div className="relative">
        {Icon && (
          <div className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-500">
            <Icon className="w-5 h-5" />
          </div>
        )}
        <input
          ref={ref}
          className={`
            w-full bg-black/50 border rounded-xl px-4 py-3 text-white 
            outline-none transition-all duration-300
            ${Icon ? 'pl-10' : ''}
            ${error 
              ? 'border-red-500/50 focus:border-red-500 focus:ring-1 focus:ring-red-500' 
              : 'border-white/10 focus:border-cyan-500 focus:ring-1 focus:ring-cyan-500'
            }
            ${className}
          `}
          {...props}
        />
      </div>
      {error && (
        <p className="mt-2 text-xs font-medium text-red-400 flex items-center">
          <span className="w-1.5 h-1.5 rounded-full bg-red-500 mr-2"></span>
          {error}
        </p>
      )}
    </div>
  )
})

Input.displayName = 'Input'

export default Input
