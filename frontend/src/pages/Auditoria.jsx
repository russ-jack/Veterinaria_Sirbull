import { useState, useEffect } from 'react'
import { useToast } from '../components/ui/ToastProvider'
import { TableSkeleton } from '../components/ui/Skeleton';
import api from '../api/axiosConfig';
import { ClipboardList, ShieldAlert, RefreshCw, Activity } from 'lucide-react';
import PageHeader from '../components/ui/PageHeader';
import DataTable from '../components/ui/DataTable';
import StatusBadge from '../components/ui/StatusBadge';
import Button from '../components/ui/Button';

export default function Auditoria() {
  const toast = useToast();
  const [logs, setLogs] = useState([]);
  const [loading, setLoading] = useState(true);
  ;

  useEffect(() => {
    fetchLogs();
  }, []);

  const fetchLogs = async () => {
    setLoading(true);
    try {
      const res = await api.get('/api/auditoria');
      setLogs(res.data);
    } catch (err) {
      toast.error("No tienes permisos o ocurrió un error al cargar la auditoría.");
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  const getActionColor = (accion) => {
    switch (accion) {
      case 'POST': return 'bg-green-500/10 text-green-400 border border-green-500/20';
      case 'PUT': return 'bg-blue-500/10 text-blue-400 border border-blue-500/20';
      case 'DELETE': return 'bg-red-500/10 text-red-400 border border-red-500/20';
      case 'LOGIN': return 'bg-purple-500/10 text-purple-400 border border-purple-500/20';
      default: return 'bg-white/5 text-slate-400 border border-white/10';
    }
  };

  const columns = [
    {
      header: 'ID',
      accessor: 'id',
      render: (item) => <span className="text-cyan-400/70 font-mono text-xs">#{item.id}</span>
    },
    {
      header: 'Fecha / Hora',
      accessor: 'timestamp',
      render: (item) => <span className="text-slate-300">{new Date(item.timestamp).toLocaleString()}</span>
    },
    {
      header: 'Usuario ID',
      accessor: 'usuario_id',
      render: (item) => (
        <span className="font-bold text-white">
          {item.usuario_id ? item.usuario_id : 'Sistema/Anónimo'}
        </span>
      )
    },
    {
      header: 'Acción',
      accessor: 'accion',
      render: (item) => (
        <span className={`px-2 py-1 rounded-full text-xs font-bold ${getActionColor(item.accion)}`}>
          {item.accion}
        </span>
      )
    },
    {
      header: 'Endpoint',
      accessor: 'endpoint',
      render: (item) => (
        <span className="font-mono text-xs text-cyan-400 max-w-[200px] truncate block" title={item.endpoint}>
          {item.endpoint}
        </span>
      )
    },
    {
      header: 'Detalle',
      accessor: 'detalle',
      render: (item) => <span className="text-slate-400 text-xs">{item.detalle || '-'}</span>
    }
  ];

  return (
    <div className="space-y-6 animate-fade-in-up">
      <PageHeader 
        title="Registro de Auditoría" 
        description="Supervisión de seguridad y cambios en el sistema"
        actions={
          <Button onClick={fetchLogs} variant="secondary" isLoading={loading}>
            <RefreshCw className={`w-4 h-4 mr-2 ${loading ? 'animate-spin' : ''}`} />
            Refrescar
          </Button>
        }
      />

      
      <DataTable 
        columns={columns}
        data={logs}
        emptyMessage="No hay registros de auditoría aún."
      />
    </div>
  );
}
