import React, { useEffect, useState, useCallback, useRef } from 'react';
import { Link } from 'react-router-dom';
import { useToast } from '../components/ui/ToastProvider';
import { TableSkeleton } from '../components/ui/Skeleton';
import { useAuthStore } from '../store/authStore';
import api from '../api/axiosConfig';
import {
  PawPrint,
  Syringe,
  Calendar,
  Camera,
  Bell,
  LogOut,
  Phone,
  Clock,
  Stethoscope,
  FileText,
  CheckCircle2,
  AlertTriangle,
  CalendarPlus,
  ChevronLeft,
  ChevronRight,
  ShoppingBag
} from 'lucide-react';
import Card from '../components/ui/Card';
import StatusBadge from '../components/ui/StatusBadge';
import StatCard from '../components/ui/StatCard';
import PageHeader from '../components/ui/PageHeader';
import Button from '../components/ui/Button';
import Modal from '../components/ui/Modal';
import Input from '../components/ui/Input';
import DataTable from '../components/ui/DataTable';

const formatDate = (value) => {
  if (!value) return '—';
  const d = new Date(value);
  if (isNaN(d.getTime())) return '—';
  return d.toLocaleDateString('es-ES', { year: 'numeric', month: 'short', day: 'numeric' });
};

const formatDateTime = (value) => {
  if (!value) return '—';
  const d = new Date(value);
  if (isNaN(d.getTime())) return '—';
  return d.toLocaleString('es-ES', { day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' });
};

const citaBadgeStatus = (estado) => {
  switch (estado) {
    case 'Programada': return 'pendiente';
    case 'Completada': return 'completado';
    case 'Cancelada': return 'cancelado';
    default: return 'pendiente';
  }
};

const calcEdad = (fechaNacimiento) => {
  if (!fechaNacimiento) return null;
  const nac = new Date(fechaNacimiento);
  const hoy = new Date();
  if (isNaN(nac.getTime())) return null;
  let años = hoy.getFullYear() - nac.getFullYear();
  const m = hoy.getMonth() - nac.getMonth();
  if (m < 0 || (m === 0 && hoy.getDate() < nac.getDate())) años--;
  if (años < 1) {
    const meses = Math.max(0, hoy.getMonth() - nac.getMonth() + 12 * (hoy.getFullYear() - nac.getFullYear()));
    return `${meses} mes${meses !== 1 ? 'es' : ''}`;
  }
  return `${años} año${años !== 1 ? 's' : ''}`;
};

const PetCard = ({ mascota, onSchedule, onViewHistorial, onUploadPhoto }) => {
  const edad = calcEdad(mascota.fecha_nacimiento);
  return (
    <Card
      variant="default"
      className="flex flex-col p-5 bg-slate-50 backdrop-blur-lg border border-slate-200 hover:bg-slate-100 transition-all duration-300 hover:-translate-y-1"
    >
      <div className="flex items-start justify-between mb-4">
        <div className="flex items-center">
          <div className="relative">
            {mascota.foto_url ? (
              <img
                src={mascota.foto_url}
                alt={mascota.nombre}
                className="w-16 h-16 rounded-2xl object-cover border border-indigo-200"
              />
            ) : (
              <div className="w-16 h-16 rounded-2xl bg-indigo-50 border border-indigo-200 flex items-center justify-center">
                <PawPrint className="w-8 h-8 text-indigo-600" />
              </div>
            )}
            <label
              className="absolute -bottom-2 -right-2 bg-slate-800 border border-slate-600 rounded-full p-1.5 cursor-pointer hover:bg-indigo-600 hover:border-indigo-500 transition-colors shadow-lg"
              onClick={(e) => {
                e.stopPropagation();
                const input = document.createElement('input');
                input.type = 'file';
                input.accept = 'image/*';
                input.onchange = (ev) => onUploadPhoto(mascota.id, ev.target.files[0]);
                input.click();
              }}
            >
              <Camera className="w-3 h-3 text-slate-900" />
            </label>
          </div>
          <div className="ml-4">
            <h4 className="text-lg font-black text-slate-900">{mascota.nombre}</h4>
            <div className="flex items-center space-x-2 mt-1 flex-wrap">
              <span className="text-xs text-indigo-600 bg-indigo-100 px-2 py-0.5 rounded-full capitalize">{mascota.especie}</span>
              {mascota.raza && <span className="text-xs text-indigo-600 bg-indigo-100 px-2 py-0.5 rounded-full capitalize">{mascota.raza}</span>}
            </div>
            {edad && (
              <p className="text-xs text-slate-400 mt-1 flex items-center">
                <Clock className="w-3 h-3 mr-1" /> {edad}
              </p>
            )}
          </div>
        </div>
      </div>

      <div className="mt-4 pt-4 border-t border-slate-200 flex gap-2">
        <Button
          variant="secondary"
          size="sm"
          onClick={() => onViewHistorial(mascota)}
          className="flex-1 text-xs"
        >
          <FileText className="w-4 h-4 mr-1" /> Historial
        </Button>
        <Button
          variant="primary"
          size="sm"
          onClick={() => onSchedule(mascota.id)}
          className="flex-1 text-xs"
        >
          <Calendar className="w-4 h-4 mr-1" /> Agendar
        </Button>
      </div>
    </Card>
  );
};

const ReminderItem = ({ recordatorio }) => {
  const isOverdue = new Date(recordatorio.proxima_dosis) < new Date();
  return (
    <Card
      variant="secondary"
      className="flex items-start space-x-3 p-4 bg-slate-50 backdrop-blur-lg border border-slate-200 transition-all duration-200 hover:bg-slate-100"
    >
      <div className="inline-flex p-2 rounded-xl bg-orange-500/10 border border-orange-500/20">
        <Syringe className="w-4 h-4 text-orange-400" />
      </div>
      <div className="flex-1">
        <div className="flex items-center justify-between">
          <h4 className="font-semibold text-slate-900">{recordatorio.tipo}</h4>
          <StatusBadge status={isOverdue ? 'vencido' : 'pendiente'} size="sm" />
        </div>
        <p className="text-xs text-indigo-600 font-medium mt-0.5">{recordatorio.mascota_nombre}</p>
        <p className="text-xs text-slate-400">
          {isOverdue ? 'Vencida' : 'Próxima dosis'}: {formatDate(recordatorio.proxima_dosis)}
        </p>
      </div>
    </Card>
  );
};

const WEEKDAYS = ['Lu', 'Ma', 'Mi', 'Ju', 'Vi', 'Sá', 'Do'];
const MONTHS = ['Enero', 'Febrero', 'Marzo', 'Abril', 'Mayo', 'Junio', 'Julio', 'Agosto', 'Septiembre', 'Octubre', 'Noviembre', 'Diciembre'];

const startOfDay = (d) => new Date(d.getFullYear(), d.getMonth(), d.getDate());
const toDateStr = (d) =>
  `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
const startOfWeek = (d) => {
  const date = startOfDay(d);
  const offset = (date.getDay() + 6) % 7;
  date.setDate(date.getDate() - offset);
  return date;
};
const addDays = (d, n) => new Date(d.getFullYear(), d.getMonth(), d.getDate() + n);
const getWeekDays = (weekStart) => Array.from({ length: 7 }, (_, i) => addDays(weekStart, i));
const weekLabel = (ws) => {
  const we = addDays(ws, 6);
  const dayFmt = (d) => d.getDate();
  const monthFmt = (d) => MONTHS[d.getMonth()].slice(0, 3);
  const sameMonth = ws.getMonth() === we.getMonth() && ws.getFullYear() === we.getFullYear();
  if (sameMonth) return `${dayFmt(ws)} – ${dayFmt(we)} ${monthFmt(ws)} ${ws.getFullYear()}`;
  if (ws.getFullYear() === we.getFullYear())
    return `${dayFmt(ws)} ${monthFmt(ws)} – ${dayFmt(we)} ${monthFmt(we)} ${ws.getFullYear()}`;
  return `${dayFmt(ws)} ${monthFmt(ws)} ${ws.getFullYear()} – ${dayFmt(we)} ${monthFmt(we)} ${we.getFullYear()}`;
};

const AgendarCitaModal = ({ isOpen, onClose, mascotas, onConfirm, citaReprogramar = null }) => {
  const toast = useToast();
  const [mascotaId, setMascotaId] = useState('');
  const [weekStart, setWeekStart] = useState(() => startOfWeek(new Date()));
  const [selectedDate, setSelectedDate] = useState(null);
  const [selectedTime, setSelectedTime] = useState('');
  const [disponibilidadPorDia, setDisponibilidadPorDia] = useState({});
  const [loadingDias, setLoadingDias] = useState(false);
  const [motivo, setMotivo] = useState('');
  const [loading, setLoading] = useState(false);
  const fetchCounter = useRef(0);

  const originalHora = citaReprogramar ? (() => {
    const d = new Date(citaReprogramar.fecha_hora);
    const pad = (n) => String(n).padStart(2, '0');
    return `${pad(d.getHours())}:${pad(d.getMinutes())}`;
  })() : null;

  useEffect(() => {
    if (isOpen) {
      if (citaReprogramar) {
        const d = new Date(citaReprogramar.fecha_hora);
        setMascotaId(citaReprogramar.mascota_id);
        setWeekStart(startOfWeek(d));
        setSelectedDate(d);
        setSelectedTime(originalHora);
        setMotivo('');
      } else {
        setMascotaId(mascotas.length === 1 ? mascotas[0].id : '');
        setWeekStart(startOfWeek(new Date()));
        setSelectedDate(null);
        setSelectedTime('');
        setMotivo('');
      }
    }
  }, [isOpen, mascotas, citaReprogramar, originalHora]);

  useEffect(() => {
    const counter = ++fetchCounter.current;
    const days = getWeekDays(weekStart);
    setLoadingDias(true);
    Promise.all(
      days.map((d) =>
        api
          .get('/api/citas/disponibilidad', { params: { fecha: toDateStr(d) } })
          .then((r) => [toDateStr(d), r.data])
          .catch(() => [toDateStr(d), null])
      )
    ).then((results) => {
      if (counter !== fetchCounter.current) return;
      setDisponibilidadPorDia((prev) => {
        const next = { ...prev };
        results.forEach(([k, v]) => { next[k] = v; });
        return next;
      });
      setLoadingDias(false);
    });
  }, [weekStart]);

  const today = startOfDay(new Date());
  const weekDays = getWeekDays(weekStart);

  const handleDayClick = (d) => {
    if (startOfDay(d) < today) return;
    if (!selectedDate || startOfDay(d).getTime() !== startOfDay(selectedDate).getTime()) {
      setSelectedTime('');
    }
    setSelectedDate(d);
  };

  const dayStatus = (d) => {
    const key = toDateStr(d);
    if (startOfDay(d) < today) return { type: 'past', label: 'Pasado' };
    const disp = disponibilidadPorDia[key];
    if (!disp) return { type: 'loading', label: '…' };
    if (!disp.disponible) return { type: 'closed', label: 'Cerrado' };
    const libres = disp.horarios.filter((s) => s.disponible).length;
    if (libres === 0) return { type: 'full', label: 'Completo' };
    return { type: 'free', label: 'Libre' };
  };

  const selectedDisponibilidad = selectedDate ? disponibilidadPorDia[toDateStr(selectedDate)] : null;
  const selectedLibres = selectedDisponibilidad?.disponible
    ? selectedDisponibilidad.horarios.filter((s) => s.disponible).length
    : 0;

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!mascotaId) { toast.error('Selecciona una mascota'); return; }
    if (!selectedDate) { toast.error('Selecciona un día en el calendario'); return; }
    if (!selectedTime) { toast.error('Selecciona una hora'); return; }
    if (!motivo.trim()) { toast.error('Indica el motivo de la cita'); return; }
    const [hh, mm] = selectedTime.split(':').map(Number);
    const fechaHora = new Date(selectedDate.getFullYear(), selectedDate.getMonth(), selectedDate.getDate(), hh, mm);
    setLoading(true);
    await onConfirm(mascotaId, fechaHora.toISOString(), motivo);
    setLoading(false);
  };

  return (
    <Modal isOpen={isOpen} onClose={onClose} title={citaReprogramar ? 'Reprogramar Cita' : 'Agendar Nueva Cita'} maxWidth="max-w-2xl lg:max-w-3xl">
      <form onSubmit={handleSubmit} className="space-y-5">
        {citaReprogramar && (
          <div className="p-3 rounded-xl bg-indigo-50 border border-indigo-200 text-sm">
            <p className="text-slate-500">
              Reprogramando: <span className="font-bold text-slate-900">{citaReprogramar.mascota_nombre}</span>
            </p>
            <p className="text-xs text-slate-400 mt-0.5">
              Actual: {formatDateTime(citaReprogramar.fecha_hora)} · Motivo: {citaReprogramar.motivo}
            </p>
          </div>
        )}

        {!citaReprogramar && (
          <div className="space-y-2">
            <label className="block text-xs font-bold text-slate-400 uppercase tracking-widest mb-2">Mascota</label>
            <select
              value={mascotaId}
              onChange={(e) => setMascotaId(Number(e.target.value))}
              className="w-full px-4 py-3 bg-white border border-slate-200 rounded-xl text-slate-900 focus:outline-none focus:border-indigo-500 focus:ring-1 focus:ring-indigo-500"
            >
              <option value="">Selecciona una mascota...</option>
              {mascotas.map((m) => (
                <option key={m.id} value={m.id}>
                  {m.nombre} ({m.especie} {m.raza || ''})
                </option>
              ))}
            </select>
          </div>
        )}

        <div className="space-y-2">
          <div className="flex items-center justify-between">
            <label className="block text-xs font-bold text-slate-400 uppercase tracking-widest mb-2">Semana</label>
            <button
              type="button"
              onClick={() => setWeekStart(startOfWeek(new Date()))}
              className="text-[11px] font-bold text-indigo-600 hover:text-indigo-500 transition-colors"
            >
              Hoy
            </button>
          </div>
          <div className="bg-black/30 border border-slate-200 rounded-2xl p-3">
            <div className="flex items-center justify-between mb-3">
              <button
                type="button"
                onClick={() => setWeekStart(addDays(weekStart, -7))}
                className="p-1.5 rounded-lg bg-slate-50 hover:bg-slate-100 text-slate-600 transition-colors"
                title="Semana anterior"
              >
                <ChevronLeft className="w-4 h-4" />
              </button>
              <span className="text-sm font-bold text-slate-900 uppercase tracking-widest">{weekLabel(weekStart)}</span>
              <button
                type="button"
                onClick={() => setWeekStart(addDays(weekStart, 7))}
                className="p-1.5 rounded-lg bg-slate-50 hover:bg-slate-100 text-slate-600 transition-colors"
                title="Semana siguiente"
              >
                <ChevronRight className="w-4 h-4" />
              </button>
            </div>

            <div className="grid grid-cols-7 gap-1.5">
              {weekDays.map((d) => {
                const key = toDateStr(d);
                const status = dayStatus(d);
                const isSelected = selectedDate && startOfDay(d).getTime() === startOfDay(selectedDate).getTime();
                const statusColor = {
                  free: 'bg-emerald-50 text-emerald-700',
                  full: 'bg-rose-50 text-rose-700',
                  closed: 'bg-orange-50 text-orange-700',
                  past: 'bg-slate-50 text-slate-500',
                  loading: 'bg-slate-50 text-slate-500',
                }[status.type];
                return (
                  <button
                    type="button"
                    key={key}
                    disabled={status.type === 'past' || status.type === 'loading'}
                    onClick={() => handleDayClick(d)}
                    className={`flex flex-col items-center rounded-xl border py-2 px-1 min-w-0 transition-all
                      ${status.type === 'past' || status.type === 'loading'
                        ? 'opacity-50 cursor-not-allowed'
                        : 'cursor-pointer hover:border-indigo-300'}
                      ${isSelected
                        ? 'border-indigo-500 bg-indigo-100 shadow-md'
                        : 'border-slate-200 bg-white'}`}
                  >
                    <span className="text-[10px] uppercase text-slate-500">{WEEKDAYS[(d.getDay() + 6) % 7]}</span>
                    <span className={`text-base font-black ${isSelected ? 'text-indigo-500' : 'text-slate-900'}`}>{d.getDate()}</span>
                    <span className={`text-[9px] font-bold mt-1 px-1.5 py-0.5 rounded-full whitespace-nowrap ${statusColor}`}>
                      {status.type === 'loading' ? '…' : status.label}
                    </span>
                  </button>
                );
              })}
            </div>
            <div className="flex items-center gap-3 mt-3 pt-3 border-t border-slate-200 text-[10px] text-slate-500 flex-wrap">
              <span className="flex items-center gap-1"><span className="w-2 h-2 rounded-full bg-emerald-500 inline-block" /> con horas libres</span>
              <span className="flex items-center gap-1"><span className="w-2 h-2 rounded-full bg-rose-500 inline-block" /> completo</span>
              <span className="flex items-center gap-1"><span className="w-2 h-2 rounded-full bg-orange-500 inline-block" /> cerrado</span>
              <span className="flex items-center gap-1"><span className="w-2 h-2 rounded-full bg-slate-100 inline-block" /> pasado</span>
            </div>
          </div>
        </div>

        <div className="space-y-2">
          <label className="block text-xs font-bold text-slate-400 uppercase tracking-widest mb-2">Hora</label>
          {!selectedDate ? (
            <div className="py-5 text-center text-sm text-slate-400">Selecciona un día para ver los horarios.</div>
          ) : loadingDias ? (
            <div className="py-5 text-center text-sm text-slate-400">Cargando horarios...</div>
          ) : !selectedDisponibilidad ? (
            <div className="py-5 text-center text-sm text-slate-400">No se pudo consultar este día.</div>
          ) : !selectedDisponibilidad.disponible ? (
            <div className="p-3 rounded-xl bg-orange-500/10 border border-orange-500/20 text-sm text-orange-300">
              Este día no hay atención. Elige otro día.
            </div>
          ) : selectedLibres === 0 && !citaReprogramar ? (
            <div className="p-3 rounded-xl bg-rose-50 border border-rose-200 text-sm text-red-300">
              Este día está completo. Elige otro día o navega a la siguiente semana.
            </div>
          ) : (
            <>
              <div className="grid grid-cols-4 sm:grid-cols-6 gap-2">
                {selectedDisponibilidad.horarios.map((s) => (
                  <button
                    key={s.hora}
                    type="button"
                    disabled={!s.disponible && !(citaReprogramar && s.hora === originalHora)}
                    onClick={() => setSelectedTime(s.hora)}
                    className={`px-2 py-2 rounded-xl text-xs font-bold border transition-colors
                      ${selectedTime === s.hora
                        ? 'bg-indigo-600 border-indigo-500 text-white'
                        : s.disponible || (citaReprogramar && s.hora === originalHora)
                          ? 'bg-slate-50 border-slate-200 text-slate-900 hover:bg-slate-100'
                          : 'bg-slate-50 border-slate-200 text-slate-400 cursor-not-allowed line-through'}`}
                  >
                    {s.hora}
                  </button>
                ))}
              </div>
              <p className="text-[11px] text-slate-500">Selecciona una hora para este día.</p>
            </>
          )}
        </div>

        {selectedDate && (
          <div className="flex items-center justify-between gap-2 p-3 rounded-xl bg-indigo-50 border border-indigo-200">
            <span className="text-sm text-slate-600 capitalize flex items-center">
              <Calendar className="w-4 h-4 mr-2 text-indigo-600 shrink-0" />
              {selectedDate.toLocaleDateString('es-ES', { weekday: 'long', day: 'numeric', month: 'long', year: 'numeric' })}
            </span>
            <span className="text-sm font-black text-indigo-500">{selectedTime || '—'}</span>
          </div>
        )}

        {!citaReprogramar && (
          <div className="space-y-2">
            <label className="block text-xs font-bold text-slate-400 uppercase tracking-widest mb-2">
              Motivo de la cita <span className="text-rose-600">*</span>
            </label>
            <input
              type="text"
              required
              value={motivo}
              onChange={(e) => setMotivo(e.target.value)}
              placeholder="Ej: Vacunación anual, control de peso, revisión de oídos..."
              className="w-full px-4 py-3 bg-white border border-slate-200 rounded-xl text-slate-900 focus:outline-none focus:border-indigo-500 focus:ring-1 focus:ring-indigo-500"
            />
          </div>
        )}

        <Button type="submit" variant="primary" className="w-full" isLoading={loading}>
          {citaReprogramar ? 'Confirmar Reprogramación' : 'Agendar Cita'}
        </Button>
      </form>
    </Modal>
  );
};

const CancelarCitaModal = ({ isOpen, onClose, cita, onConfirm }) => {
  const toast = useToast();
  const [motivo, setMotivo] = useState('');
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    if (isOpen) setMotivo('');
  }, [isOpen]);

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!motivo.trim()) { toast.error('Indica el motivo de la cancelación'); return; }
    setLoading(true);
    await onConfirm(cita.id, motivo);
    setLoading(false);
  };

  return (
    <Modal isOpen={isOpen} onClose={onClose} title="Cancelar Cita" maxWidth="max-w-md">
      <div className="mb-4 flex items-start space-x-3 p-4 rounded-2xl bg-rose-50 border border-rose-200">
        <AlertTriangle className="w-5 h-5 text-rose-600 mt-0.5" />
        <div>
          <p className="text-slate-900 font-semibold">{cita ? `${cita.mascota_nombre} — ${formatDateTime(cita.fecha_hora)}` : ''}</p>
          <p className="text-xs text-slate-400">La cancelación quedará registrada en el sistema.</p>
        </div>
      </div>
      <form onSubmit={handleSubmit} className="space-y-5">
        <Input
          label="Motivo de cancelación"
          type="text"
          value={motivo}
          onChange={(e) => setMotivo(e.target.value)}
          placeholder="Ej: Impago, cambio de planes, urgencia..."
        />
        <Button type="submit" variant="danger" className="w-full" isLoading={loading}>
          Confirmar Cancelación
        </Button>
      </form>
    </Modal>
  );
};

const HistorialModal = ({ isOpen, onClose, mascota, historial, loading }) => {
  const vacunas = historial?.vacunas || [];
  const consultas = historial?.consultas || [];

  return (
    <Modal isOpen={isOpen} onClose={onClose} title={`Historial de ${mascota?.nombre || ''}`} maxWidth="max-w-2xl">
      {loading ? (
        <TableSkeleton rows={3} columns={3} />
      ) : (
        <div className="space-y-6">
          <div>
            <h3 className="text-sm font-bold text-slate-900 flex items-center mb-3">
              <Syringe className="w-4 h-4 mr-2 text-indigo-600" /> Vacunas
            </h3>
            {vacunas.length === 0 ? (
              <p className="text-sm text-slate-400">Aún no tiene vacunas registradas.</p>
            ) : (
              <div className="space-y-2">
                {vacunas.map((v) => (
                  <div key={v.id} className="flex items-center justify-between p-3 rounded-xl bg-slate-50 border border-slate-200">
                    <div>
                      <p className="text-slate-900 font-semibold text-sm">{v.tipo}</p>
                      <p className="text-xs text-slate-400">Aplicada: {formatDate(v.fecha_aplicacion)}</p>
                    </div>
                    {v.proxima_dosis && (
                      <div className="text-right">
                        <p className="text-xs text-slate-400">Próxima dosis</p>
                        <p className="text-xs text-indigo-600 font-bold">{formatDate(v.proxima_dosis)}</p>
                      </div>
                    )}
                  </div>
                ))}
              </div>
            )}
          </div>

          <div>
            <h3 className="text-sm font-bold text-slate-900 flex items-center mb-3">
              <Stethoscope className="w-4 h-4 mr-2 text-indigo-600" /> Consultas
            </h3>
            {consultas.length === 0 ? (
              <p className="text-sm text-slate-400">Aún no tiene consultas registradas.</p>
            ) : (
              <div className="space-y-2">
                {consultas.map((c) => (
                  <div key={c.id} className="p-3 rounded-xl bg-slate-50 border border-slate-200">
                    <div className="flex items-center justify-between">
                      <p className="text-xs text-slate-400">{formatDateTime(c.fecha)}</p>
                      {c.peso != null && <span className="text-xs text-slate-400 font-mono">{c.peso} kg</span>}
                    </div>
                    <p className="text-slate-900 font-semibold text-sm mt-1">Diagnóstico: {c.diagnostico}</p>
                    {c.tratamiento && <p className="text-xs text-slate-400 mt-0.5">Tratamiento: {c.tratamiento}</p>}
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      )}
    </Modal>
  );
};

export default function PortalCliente() {
  const toast = useToast();
  const { username, logout } = useAuthStore();
  const [cliente, setCliente] = useState(null);
  const [mascotas, setMascotas] = useState([]);
  const [recordatorios, setRecordatorios] = useState([]);
  const [citas, setCitas] = useState([]);
  const [loading, setLoading] = useState(true);

  const [showCitaModal, setShowCitaModal] = useState(false);
  const [citaAReprogramar, setCitaAReprogramar] = useState(null);
  const [citaACancelar, setCitaACancelar] = useState(null);
  const [mascotaHistorial, setMascotaHistorial] = useState(null);
  const [historial, setHistorial] = useState({ vacunas: [], consultas: [] });
  const [loadingHistorial, setLoadingHistorial] = useState(false);

  const fetchAll = useCallback(async () => {
    try {
      const [meRes, mascotasRes, citasRes, recRes] = await Promise.all([
        api.get('/api/clientes/me'),
        api.get('/api/mascotas'),
        api.get('/api/citas/mias'),
        api.get('/api/recordatorios'),
      ]);
      setCliente(meRes.data);
      setMascotas(mascotasRes.data);
      setCitas(citasRes.data);
      setRecordatorios(recRes.data);
    } catch (err) {
      console.error('Error fetching data', err);
      toast.error('Error al cargar los datos. Por favor intenta de nuevo.');
    } finally {
      setLoading(false);
    }
  }, [toast]);

  useEffect(() => {
    fetchAll();
  }, [fetchAll]);

  const handleLogout = () => {
    logout();
    window.location.href = '/';
  };

  const handlePhotoUpload = async (mascotaId, file) => {
    if (!file) return;
    const reader = new FileReader();
    reader.onloadend = async () => {
      try {
        await api.put(`/api/mascotas/${mascotaId}/foto`, { foto_base64: reader.result });
        setMascotas((prev) => prev.map((m) => (m.id === mascotaId ? { ...m, foto_url: reader.result } : m)));
        toast.success('Foto actualizada correctamente');
      } catch (err) {
        console.error('Error al subir foto', err);
        toast.error('Error al subir la foto');
      }
    };
    reader.readAsDataURL(file);
  };

  const handleConfirmCita = async (mascotaId, fechaHora, motivo) => {
    try {
      await api.post('/api/citas', { mascota_id: mascotaId, fecha_hora: fechaHora, motivo });
      setShowCitaModal(false);
      toast.success('Cita solicitada correctamente. Te confirmaremos pronto.');
      fetchAll();
    } catch (err) {
      console.error('Error al programar cita', err);
      toast.error(err.response?.data?.detail || 'No se pudo programar la cita.');
    }
  };

  const handleConfirmCancelar = async (citaId, motivo) => {
    try {
      await api.put(`/api/citas/${citaId}/cancelar`, { motivo_cancelacion: motivo });
      setCitaACancelar(null);
      toast.success('Cita cancelada correctamente.');
      fetchAll();
    } catch (err) {
      console.error('Error al cancelar cita', err);
      toast.error(err.response?.data?.detail || 'No se pudo cancelar la cita.');
    }
  };

  const handleConfirmReprogramar = async (citaId, fechaHora) => {
    try {
      await api.put(`/api/citas/${citaId}/reprogramar`, { fecha_hora: fechaHora });
      setCitaAReprogramar(null);
      toast.success('Cita reprogramada correctamente.');
      fetchAll();
    } catch (err) {
      console.error('Error al reprogramar cita', err);
      toast.error(err.response?.data?.detail || 'No se pudo reprogramar la cita.');
    }
  };

  const handleViewHistorial = async (mascota) => {
    setMascotaHistorial(mascota);
    setHistorial({ vacunas: [], consultas: [] });
    setLoadingHistorial(true);
    try {
      const res = await api.get(`/api/mascotas/${mascota.id}/historial`);
      setHistorial(res.data);
    } catch (err) {
      console.error('Error al cargar historial', err);
      toast.error('No se pudo cargar el historial.');
    } finally {
      setLoadingHistorial(false);
    }
  };

  const citasPendientes = citas.filter((c) => c.estado === 'Programada');

  const citasColumns = [
    {
      header: 'Fecha y Hora',
      accessor: 'fecha_hora',
      render: (item) => <span className="text-slate-900 font-semibold whitespace-nowrap">{formatDateTime(item.fecha_hora)}</span>,
    },
    {
      header: 'Mascota',
      accessor: 'mascota_nombre',
      render: (item) => <span className="text-indigo-600 font-bold">{item.mascota_nombre}</span>,
    },
    { header: 'Motivo', accessor: 'motivo', render: (item) => <span className="text-slate-600">{item.motivo}</span> },
    {
      header: 'Estado',
      accessor: 'estado',
      render: (item) => <StatusBadge status={citaBadgeStatus(item.estado)} size="sm" />,
    },
    {
      header: 'Acciones',
      accessor: 'acciones',
      render: (item) =>
        item.estado === 'Programada' ? (
          <div className="flex items-center space-x-2">
            <Button variant="secondary" size="sm" onClick={() => setCitaAReprogramar(item)}>
              Reprogramar
            </Button>
            <Button variant="danger" size="sm" onClick={() => setCitaACancelar(item)}>
              Cancelar
            </Button>
          </div>
        ) : (
          <span className="text-slate-500 text-xs">—</span>
        ),
    },
  ];

  return (
    <div className="min-h-screen bg-slate-50 font-sans text-slate-600 selection:bg-indigo-600 selection:text-white">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-8 animate-fade-in-up">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <PageHeader
          title={`Hola, ${cliente?.nombre?.split(' ')[0] || username || ''} 👋`}
          description="Bienvenido al portal del paciente. Gestiona las citas y la salud de tus mascotas."
          icon={<PawPrint className="w-6 h-6 text-indigo-600" />}
        />
        <div className="flex items-center gap-2 self-start">
          <Link to="/tienda" className="inline-flex items-center gap-2 px-4 py-2 rounded-xl border border-indigo-200 bg-white text-indigo-600 hover:bg-indigo-50 font-semibold text-sm transition-colors">
            <ShoppingBag className="w-4 h-4" /> Tienda
          </Link>
          <Button variant="ghost" onClick={handleLogout}>
            <LogOut className="w-4 h-4 mr-2" /> Cerrar sesión
          </Button>
        </div>
      </div>

      {loading ? (
        <TableSkeleton rows={5} columns={4} />
      ) : (
        <>
          {/* KPIs */}
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-6">
            <StatCard title="Mascotas Registradas" value={mascotas.length} icon={PawPrint} />
            <StatCard title="Citas Pendientes" value={citasPendientes.length} icon={Calendar} />
            <StatCard title="Vacunas por Vencer" value={recordatorios.length} icon={Syringe} />
            <StatCard title="Contacto" value={cliente?.telefono || '—'} icon={Phone} />
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
            {/* Main content */}
            <div className="lg:col-span-2 space-y-8">
              {/* Mis Citas */}
              <section>
                <div className="flex items-center justify-between mb-4">
                  <h3 className="text-lg font-bold text-slate-900 flex items-center">
                    <Calendar className="w-5 h-5 mr-2 text-indigo-600" />
                    Mis Citas
                  </h3>
                  <Button variant="secondary" size="sm" onClick={() => setShowCitaModal(true)}>
                    <CalendarPlus className="w-4 h-4 mr-1" /> Agendar Cita
                  </Button>
                </div>
                <DataTable
                  columns={citasColumns}
                  data={citas}
                  emptyMessage="No tienes citas. Agenda la primera con el botón superior."
                />
              </section>

              {/* Mis Mascotas */}
              <section>
                <h3 className="text-lg font-bold text-slate-900 flex items-center mb-4">
                  <PawPrint className="w-5 h-5 mr-2 text-indigo-600" />
                  Mis Mascotas
                </h3>
                {mascotas.length === 0 ? (
                  <Card className="text-center py-10 bg-slate-50 backdrop-blur-lg border border-slate-200">
                    <PawPrint className="w-10 h-10 mx-auto mb-3 text-slate-500" />
                    <p className="text-slate-400">
                      No tienes mascotas registradas aún. Por favor comunícate con recepción.
                    </p>
                  </Card>
                ) : (
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                    {mascotas.map((mascota) => (
                      <PetCard
                        key={mascota.id}
                        mascota={mascota}
                        onSchedule={() => setShowCitaModal(true)}
                        onViewHistorial={handleViewHistorial}
                        onUploadPhoto={handlePhotoUpload}
                      />
                    ))}
                  </div>
                )}
              </section>
            </div>

            {/* Sidebar: Alertas de vacunación */}
            <aside className="space-y-6">
              <h3 className="text-lg font-bold text-slate-900 flex items-center mb-4">
                <Bell className="w-5 h-5 mr-2 text-orange-400" />
                Alertas de Vacunación
              </h3>
              {recordatorios.length === 0 ? (
                <Card className="text-center py-8 bg-slate-50 backdrop-blur-lg border border-slate-200">
                  <CheckCircle2 className="w-10 h-10 mx-auto mb-3 text-emerald-600" />
                  <p className="text-slate-400">No tienes vacunas próximas a vencer.</p>
                </Card>
              ) : (
                <div className="space-y-4">
                  {recordatorios.map((r) => (
                    <ReminderItem key={r.vacuna_id} recordatorio={r} />
                  ))}
                </div>
              )}

              <div className="p-4 rounded-2xl bg-indigo-50 border border-indigo-100">
                <div className="flex items-start space-x-3">
                  <Phone className="w-5 h-5 text-indigo-600 mt-0.5" />
                  <div>
                    <p className="text-sm font-semibold text-slate-900">¿Necesitas ayuda?</p>
                    <p className="text-xs text-slate-400">
                      Si tu mascota requiere atención, llámanos o acércate a recepción para agendar una cita.
                    </p>
                  </div>
                </div>
              </div>
            </aside>
          </div>
        </>
      )}

      <AgendarCitaModal
        isOpen={showCitaModal}
        onClose={() => setShowCitaModal(false)}
        mascotas={mascotas}
        onConfirm={handleConfirmCita}
      />

      <AgendarCitaModal
        isOpen={!!citaAReprogramar}
        onClose={() => setCitaAReprogramar(null)}
        mascotas={mascotas}
        citaReprogramar={citaAReprogramar}
        onConfirm={(mascotaId, fechaHora) => handleConfirmReprogramar(citaAReprogramar.id, fechaHora)}
      />

      <CancelarCitaModal
        isOpen={!!citaACancelar}
        onClose={() => setCitaACancelar(null)}
        cita={citaACancelar}
        onConfirm={handleConfirmCancelar}
      />

      <HistorialModal
        isOpen={!!mascotaHistorial}
        onClose={() => setMascotaHistorial(null)}
        mascota={mascotaHistorial}
        historial={historial}
        loading={loadingHistorial}
      />
      </div>
    </div>
  );
}
