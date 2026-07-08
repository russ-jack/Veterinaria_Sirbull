import React from 'react'
import { motion } from 'framer-motion'
import { Inbox } from 'lucide-react'

export default function DataTable({ 
  columns, 
  data, 
  keyExtractor = (item) => item.id,
  onRowClick,
  emptyMessage = "No hay datos disponibles"
}) {
  return (
    <div className="w-full overflow-hidden rounded-2xl border border-white/5 bg-black/20">
      <div className="overflow-x-auto">
        <table className="w-full text-left border-collapse">
          <thead>
            <tr className="border-b border-white/10 bg-white/5">
              {columns.map((col, i) => (
                <th key={i} className="px-6 py-4 text-xs font-bold text-slate-400 uppercase tracking-widest whitespace-nowrap">
                  {col.header}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {data.length === 0 ? (
              <tr>
                <td colSpan={columns.length} className="px-6 py-12 text-center text-slate-500">
                  <div className="flex flex-col items-center justify-center">
                    <Inbox className="w-10 h-10 mb-3 opacity-20" />
                    <p>{emptyMessage}</p>
                  </div>
                </td>
              </tr>
            ) : (
              data.map((item, rowIndex) => (
                <motion.tr 
                  initial={{ opacity: 0, y: 10 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{ duration: 0.3, delay: rowIndex * 0.05 }}
                  key={keyExtractor(item)}
                  onClick={() => onRowClick && onRowClick(item)}
                  className={`
                    border-b border-white/5 last:border-0 
                    ${onRowClick ? 'cursor-pointer hover:bg-white/5 hover:bg-cyan-900/10 transition-colors' : ''}
                  `}
                >
                  {columns.map((col, colIndex) => (
                    <td key={colIndex} className="px-6 py-4 text-sm text-slate-300">
                      {col.render ? col.render(item) : item[col.accessor]}
                    </td>
                  ))}
                </motion.tr>
              ))
            )}
          </tbody>
        </table>
      </div>
    </div>
  )
}
