import { useState, useEffect } from 'react';
import api from '../api/axiosConfig';
import { ClipboardList, ShieldAlert, CheckCircle, Search } from 'lucide-react';

export default function Auditoria() {
  const [logs, setLogs] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    fetchLogs();
  }, []);

  const fetchLogs = async () => {
    try {
      const res = await api.get('/api/auditoria');
      setLogs(res.data);
    } catch (err) {
      setError("No tienes permisos o ocurrió un error al cargar la auditoría.");
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  const getActionColor = (accion) => {
    switch (accion) {
      case 'POST': return 'bg-green-100 text-green-800 border-green-200';
      case 'PUT': return 'bg-blue-100 text-blue-800 border-blue-200';
      case 'DELETE': return 'bg-red-100 text-red-800 border-red-200';
      case 'LOGIN': return 'bg-purple-100 text-purple-800 border-purple-200';
      default: return 'bg-gray-100 text-gray-800 border-gray-200';
    }
  };

  return (
    <div className="space-y-6 animate-fade-in">
      <header className="flex justify-between items-end">
        <div>
          <h2 className="text-3xl font-bold text-gray-800 flex items-center">
            <ClipboardList className="w-8 h-8 mr-3 text-clinical-blue" />
            Registro de Auditoría
          </h2>
          <p className="text-gray-500 mt-1">Supervisión de seguridad y cambios en el sistema</p>
        </div>
      </header>

      {error ? (
        <div className="bg-red-50 border-l-4 border-red-500 p-4 rounded-md flex items-start">
          <ShieldAlert className="w-5 h-5 text-red-500 mr-3 mt-0.5" />
          <p className="text-red-700">{error}</p>
        </div>
      ) : (
        <div className="glass-panel overflow-hidden">
          <div className="p-4 border-b border-gray-200/50 bg-white/40 flex justify-between items-center">
            <h3 className="font-bold text-gray-700">Últimos 100 Eventos</h3>
            <button onClick={fetchLogs} className="btn-secondary text-sm">Refrescar</button>
          </div>
          
          <div className="p-0 overflow-x-auto">
            <table className="w-full text-left border-collapse">
              <thead className="bg-gray-50/80 text-gray-600 text-xs uppercase tracking-wider sticky top-0">
                <tr>
                  <th className="p-4 font-semibold">ID</th>
                  <th className="p-4 font-semibold">Fecha / Hora</th>
                  <th className="p-4 font-semibold">Usuario ID</th>
                  <th className="p-4 font-semibold">Acción</th>
                  <th className="p-4 font-semibold">Endpoint</th>
                  <th className="p-4 font-semibold">Detalle</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-100/50 text-sm">
                {loading ? (
                  <tr>
                    <td colSpan="6" className="p-8 text-center text-gray-500">Cargando registros...</td>
                  </tr>
                ) : logs.length === 0 ? (
                  <tr>
                    <td colSpan="6" className="p-8 text-center text-gray-500">No hay registros de auditoría aún.</td>
                  </tr>
                ) : (
                  logs.map((log) => (
                    <tr key={log.id} className="hover:bg-white/40 transition-colors">
                      <td className="p-4 text-gray-500 font-mono text-xs">#{log.id}</td>
                      <td className="p-4 text-gray-700 whitespace-nowrap">
                        {new Date(log.timestamp).toLocaleString()}
                      </td>
                      <td className="p-4">
                        <span className="font-bold text-gray-800">
                          {log.usuario_id ? log.usuario_id : 'Sistema/Anónimo'}
                        </span>
                      </td>
                      <td className="p-4">
                        <span className={`px-2 py-1 rounded-full text-xs font-bold border shadow-sm ${getActionColor(log.accion)}`}>
                          {log.accion}
                        </span>
                      </td>
                      <td className="p-4 font-mono text-xs text-clinical-blue max-w-[200px] truncate" title={log.endpoint}>
                        {log.endpoint}
                      </td>
                      <td className="p-4 text-gray-600">
                        {log.detalle || '-'}
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
}
