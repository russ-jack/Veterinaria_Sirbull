from pydantic import BaseModel, EmailStr, ConfigDict, field_validator
from typing import List, Optional
from datetime import date, datetime

# --- Auth Schemas ---
class Token(BaseModel):
    access_token: str
    token_type: str

class TokenData(BaseModel):
    username: Optional[str] = None

# --- Usuario Schemas ---
class UsuarioBase(BaseModel):
    username: str
    rol: str
    email: Optional[str] = None

class UsuarioCreate(UsuarioBase):
    password: str

class UsuarioUpdate(BaseModel):
    username: Optional[str] = None
    rol: Optional[str] = None
    password: Optional[str] = None
    is_active: Optional[bool] = None
    email: Optional[str] = None

class Usuario(UsuarioBase):
    id: int
    is_active: bool
    class Config:
        from_attributes = True

# --- Mascota Schemas ---
class MascotaBase(BaseModel):
    nombre: str
    especie: str
    raza: Optional[str] = None
    fecha_nacimiento: Optional[date] = None
    foto_url: Optional[str] = None

class FotoRequest(BaseModel):
    foto_base64: str

class MascotaCreate(MascotaBase):
    activo: Optional[bool] = True

# --- Exámenes Auxiliares (catálogo) ---
class ExamenAuxiliarBase(BaseModel):
    nombre: str
    descripcion: Optional[str] = None
    precio: Optional[float] = 0.0
    tiempo_estimado: Optional[str] = None
    activo: Optional[bool] = True

class ExamenAuxiliarCreate(ExamenAuxiliarBase):
    pass

class ExamenAuxiliar(ExamenAuxiliarBase):
    id: int
    model_config = ConfigDict(from_attributes=True)

# --- Órdenes Médicas ---
class RecetaMedicaBase(BaseModel):
    nombre_medicamento: str
    dosis: Optional[str] = None
    cantidad: Optional[str] = None
    indicaciones: Optional[str] = None
    producto_id: Optional[int] = None

class RecetaMedicaCreate(RecetaMedicaBase):
    pass

class RecetaMedica(RecetaMedicaBase):
    id: int
    consulta_id: int
    fecha: datetime
    producto_nombre: Optional[str] = None
    mascota_nombre: Optional[str] = None
    model_config = ConfigDict(from_attributes=True)

class OrdenExamenBase(BaseModel):
    examen_auxiliar_id: int
    resultado: Optional[str] = None
    observaciones: Optional[str] = None

class OrdenExamenCreate(OrdenExamenBase):
    pass

class OrdenExamenUpdate(BaseModel):
    resultado: Optional[str] = None
    estado: Optional[str] = None
    observaciones: Optional[str] = None

class OrdenExamen(OrdenExamenBase):
    id: int
    consulta_id: Optional[int] = None
    cita_id: Optional[int] = None
    estado: str = "PENDIENTE"
    fecha: datetime
    examen_nombre: Optional[str] = None
    mascota_nombre: Optional[str] = None
    model_config = ConfigDict(from_attributes=True)

class ReferenciaMedicaBase(BaseModel):
    centro_destino: str
    especialidad: Optional[str] = None
    motivo: str

class ReferenciaMedicaCreate(ReferenciaMedicaBase):
    pass

class ReferenciaMedica(ReferenciaMedicaBase):
    id: int
    consulta_id: int
    estado: str = "ACTIVA"
    fecha: datetime
    mascota_nombre: Optional[str] = None
    model_config = ConfigDict(from_attributes=True)

class OrdenesMedicasCliente(BaseModel):
    recetas: List[RecetaMedica]
    examenes: List[OrdenExamen]
    referencias: List[ReferenciaMedica]

# --- Vacuna Schemas (definidos antes de Mascota para poder anidar la lista) ---
class VacunaBase(BaseModel):
    tipo: str = ""
    fecha_aplicacion: date
    proxima_dosis: Optional[date] = None
    producto_id: Optional[int] = None
    intervalo_dias: Optional[int] = None

class VacunaCreate(VacunaBase):
    pass

class Vacuna(VacunaBase):
    id: int
    mascota_id: int
    veterinario_id: int
    producto_nombre: Optional[str] = None
    model_config = ConfigDict(from_attributes=True)

class ConsultaBase(BaseModel):
    diagnostico: str
    tratamiento: str
    peso: Optional[float] = None
    cita_id: Optional[int] = None

class ConsultaCreate(ConsultaBase):
    recetas: Optional[List[RecetaMedicaCreate]] = []
    examenes: Optional[List[OrdenExamenCreate]] = []
    referencia: Optional[ReferenciaMedicaCreate] = None

class Consulta(ConsultaBase):
    id: int
    fecha: datetime
    veterinario_id: int
    mascota_id: int
    cita_motivo: Optional[str] = None
    model_config = ConfigDict(from_attributes=True)

class Mascota(MascotaBase):
    id: int
    cliente_id: int
    activo: bool = True
    vacunas: List[Vacuna] = []
    consultas: List[Consulta] = []
    class Config:
        from_attributes = True

# --- Cliente Schemas ---
class ClienteBase(BaseModel):
    dni: str
    nombre: str
    telefono: str
    email: Optional[EmailStr] = None
    foto_url: Optional[str] = None

class ClienteCreate(ClienteBase):
    username: Optional[str] = None
    password: Optional[str] = None

class Cliente(ClienteBase):
    id: int
    usuario_id: Optional[int] = None
    mascotas: List[Mascota] = []
    class Config:
        from_attributes = True

class RegistroClienteRequest(BaseModel):
    username: str
    password: str
    dni: str
    nombre: str
    telefono: str
    email: EmailStr

class RecuperarPasswordRequest(BaseModel):
    email: EmailStr

class ResetPasswordRequest(BaseModel):
    token: str
    new_password: str

# --- Cita Schemas ---
class CitaBase(BaseModel):
    fecha_hora: datetime
    motivo: str
    tipo: Optional[str] = "Consulta médica"
    examen_auxiliar_id: Optional[int] = None
    mascota_id: int
    veterinario_id: Optional[int] = None

class CitaCreate(CitaBase):
    pass

class Cita(CitaBase):
    id: int
    estado: str
    motivo_cancelacion: Optional[str] = None
    veterinario_nombre: Optional[str] = None
    examen_auxiliar_nombre: Optional[str] = None
    class Config:
        from_attributes = True

class CitaConMascota(CitaBase):
    id: int
    estado: str
    motivo_cancelacion: Optional[str] = None
    mascota_nombre: str
    veterinario_nombre: Optional[str] = None
    examen_auxiliar_nombre: Optional[str] = None
    model_config = ConfigDict(from_attributes=True)

class CancelarCitaRequest(BaseModel):
    motivo_cancelacion: str

class ReprogramarCitaRequest(BaseModel):
    fecha_hora: datetime
    motivo: Optional[str] = None

# --- Producto Schemas ---
class ProductoBase(BaseModel):
    sku: str
    codigo_barra: Optional[str] = None
    nombre: str
    descripcion: Optional[str] = None
    precio: float
    stock: int
    stock_minimo: int
    fecha_vencimiento: Optional[date] = None
    es_perecible: bool = False
    precio_compra: float = 0.0
    estado_almacen: str = "Disponible"
    proveedor_id: Optional[int] = None
    categoria_id: Optional[int] = None
    familia_id: Optional[int] = None
    marca_id: Optional[int] = None
    imagen: Optional[str] = None

    @field_validator("es_perecible", mode="before")
    @classmethod
    def _coerce_es_perecible(cls, v):
        return False if v is None else v

class ProductoCreate(ProductoBase):
    pass

class StockAlmacenItem(BaseModel):
    almacen: str
    cantidad: int

class Producto(ProductoBase):
    id: int
    proveedor_nombre: Optional[str] = None
    categoria_nombre: Optional[str] = None
    familia_nombre: Optional[str] = None
    marca_nombre: Optional[str] = None
    stock_por_almacen: List[StockAlmacenItem] = []
    class Config:
        from_attributes = True

class MovimientoAlmacenRequest(BaseModel):
    producto_id: int
    cantidad: int
    almacen_origen: str
    almacen_destino: str
    observacion: Optional[str] = None

# --- Catálogo: Categorías, Familias y Marcas ---
class Categoria(BaseModel):
    id: int
    nombre: str
    class Config:
        from_attributes = True

class CategoriaCreate(BaseModel):
    nombre: str

class Familia(BaseModel):
    id: int
    nombre: str
    class Config:
        from_attributes = True

class FamiliaCreate(BaseModel):
    nombre: str

class Marca(BaseModel):
    id: int
    nombre: str
    class Config:
        from_attributes = True

class MarcaCreate(BaseModel):
    nombre: str


# --- Pagos (simulados) ---
class PagoCreate(BaseModel):
    metodo: str
    monto: Optional[float] = None
    tipo_comprobante: Optional[str] = "Boleta"
    documento_fiscal: Optional[str] = None


class Pago(BaseModel):
    id: int
    cita_id: Optional[int] = None
    monto: float
    metodo: str
    estado: str
    referencia: Optional[str] = None
    fecha: datetime
    tipo_comprobante: Optional[str] = "Boleta"
    documento_fiscal: Optional[str] = None
    serie: Optional[str] = None
    numero: Optional[str] = None
    comprobante: Optional[str] = None
    model_config = ConfigDict(from_attributes=True)


# --- Configuración simple (clave/valor) ---
class ConfiguracionItem(BaseModel):
    clave: str
    valor: Optional[str] = None


class NextSkuResponse(BaseModel):
    sku: str

# --- Movimientos de Stock ---
class MovimientoStock(BaseModel):
    id: int
    producto_id: int
    producto_nombre: Optional[str] = None
    fecha: datetime
    tipo_movimiento: str
    cantidad: int
    estado_anterior: Optional[str] = None
    estado_nuevo: Optional[str] = None
    observacion: Optional[str] = None
    referencia: Optional[str] = None
    usuario_id: Optional[int] = None
    usuario_nombre: Optional[str] = None
    model_config = ConfigDict(from_attributes=True)

class CambioEstadoAlmacenRequest(BaseModel):
    estado: str
    observacion: Optional[str] = None

# --- Proveedor Schemas ---
class ProveedorBase(BaseModel):
    ruc: str
    razon_social: str
    contacto: Optional[str] = None
    telefono: Optional[str] = None
    direccion: Optional[str] = None
    email: Optional[str] = None
    moneda: str = "SOL"

class ProveedorCreate(ProveedorBase):
    pass

class Proveedor(ProveedorBase):
    id: int
    model_config = ConfigDict(from_attributes=True)

# --- Ingresos de Mercadería ---
class IngresoDetalleCreate(BaseModel):
    producto_id: int
    cantidad: int
    precio_unitario: float
    precio_venta: Optional[float] = None
    fecha_vencimiento: Optional[date] = None

class IngresoDetalle(BaseModel):
    id: int
    producto_id: int
    cantidad: int
    precio_unitario: float
    precio_venta: Optional[float] = None
    fecha_vencimiento: Optional[date] = None
    subtotal: float
    producto_nombre: Optional[str] = None
    model_config = ConfigDict(from_attributes=True)

class IngresoCreate(BaseModel):
    proveedor_id: int
    tipo_pago: str = "Contado"
    tipo_comprobante: str = "Factura"
    serie: Optional[str] = None
    numero: Optional[str] = None
    numero_factura: Optional[str] = None
    detalles: List[IngresoDetalleCreate]

class Ingreso(BaseModel):
    id: int
    fecha: datetime
    proveedor_id: int
    tipo_pago: str
    tipo_comprobante: str
    serie: Optional[str] = None
    numero: Optional[str] = None
    numero_factura: Optional[str] = None
    total: float
    proveedor_nombre: Optional[str] = None
    detalles: List[IngresoDetalle] = []
    model_config = ConfigDict(from_attributes=True)

# --- Vacuna Schemas (definidos arriba, antes de Mascota) ---

# --- Historial Clínico (lectura para el Cliente) ---
class HistorialMascota(BaseModel):
    vacunas: List[Vacuna]
    consultas: List[Consulta]
    recetas: List[RecetaMedica] = []
    examenes: List[OrdenExamen] = []
    referencias: List[ReferenciaMedica] = []

# --- Ventas Schemas ---
class DetalleVentaBase(BaseModel):
    producto_id: int
    cantidad: int
    precio_unitario: float

class DetalleVentaCreate(DetalleVentaBase):
    pass

class DetalleVenta(DetalleVentaBase):
    id: int
    subtotal: float
    producto_nombre: Optional[str] = None
    model_config = ConfigDict(from_attributes=True)

class VentaBase(BaseModel):
    cliente_id: Optional[int] = None
    metodo_pago: str
    tipo_comprobante: str = "Boleta"
    documento_fiscal: Optional[str] = None
    nota_credito_id: Optional[int] = None

class VentaCreate(VentaBase):
    detalles: List[DetalleVentaCreate]

class Venta(VentaBase):
    id: int
    fecha: datetime
    total: float
    estado: str = "Pendiente"
    serie: Optional[str] = None
    numero: Optional[str] = None
    comprobante: Optional[str] = None
    monto_nota: Optional[float] = 0.0
    codigo_recojo: Optional[str] = None
    cliente_nombre: Optional[str] = None
    usuario_id: Optional[int] = None
    vendedor_nombre: Optional[str] = None
    detalles: List[DetalleVenta]
    model_config = ConfigDict(from_attributes=True)

class DevolucionRequest(BaseModel):
    tipo: str
    motivo: Optional[str] = None
    monto: Optional[float] = None

class NotaCredito(BaseModel):
    id: int
    codigo: Optional[str] = None
    cliente_id: Optional[int] = None
    venta_id: Optional[int] = None
    monto: float = 0.0
    saldo: float = 0.0
    fecha_emision: datetime
    fecha_vencimiento: Optional[datetime] = None
    estado: str = "ACTIVA"
    motivo: Optional[str] = None
    cliente_nombre: Optional[str] = None
    vigente: bool = False
    model_config = ConfigDict(from_attributes=True)

class Devolucion(BaseModel):
    id: int
    venta_id: int
    cliente_id: Optional[int] = None
    tipo: str
    monto: float = 0.0
    motivo: Optional[str] = None
    fecha: datetime
    usuario_id: Optional[int] = None
    nota_credito_id: Optional[int] = None
    venta: Optional[Venta] = None
    model_config = ConfigDict(from_attributes=True)

# --- Auditoria Schemas ---
class AuditoriaBase(BaseModel):
    usuario_id: Optional[int]
    accion: str
    endpoint: str
    resource_id: Optional[str]
    detalle: Optional[str]

class Auditoria(AuditoriaBase):
    id: int
    timestamp: datetime
    model_config = ConfigDict(from_attributes=True)

# --- Horarios de Atención y Disponibilidad ---
class HorarioConfig(BaseModel):
    dias: List[int] = [1, 2, 3, 4, 5, 6]
    hora_inicio: str = "09:00"
    hora_fin: str = "18:00"
    duracion_min: int = 30

class HorarioSlot(BaseModel):
    hora: str
    disponible: bool

class DisponibilidadDia(BaseModel):
    fecha: date
    dia: int
    disponible: bool
    horarios: List[HorarioSlot]
