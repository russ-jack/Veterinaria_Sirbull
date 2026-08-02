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
        <label className="block text-xs font-bold text-slate-500 uppercase tracking-widest mb-2">
          {label}
        </label>
      )}
      <div className="relative">
        {Icon && (
          <div className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-400">
            <Icon className="w-5 h-5" />
          </div>
        )}
        <input
          ref={ref}
          className={`
            w-full bg-white border rounded-xl px-4 py-3 text-slate-900 placeholder:text-slate-400 
            outline-none transition-all duration-300
            ${Icon ? 'pl-10' : ''}
            ${error 
              ? 'border-rose-300 focus:border-rose-500 focus:ring-2 focus:ring-rose-500/20' 
              : 'border-slate-200 focus:border-indigo-500 focus:ring-2 focus:ring-indigo-500/20'
            }
            ${className}
          `}
          {...props}
        />
      </div>
      {error && (
        <p className="mt-2 text-xs font-medium text-rose-600 flex items-center">
          <span className="w-1.5 h-1.5 rounded-full bg-rose-500 mr-2"></span>
          {error}
        </p>
      )}
    </div>
  )
})

Input.displayName = 'Input'

export default Input
