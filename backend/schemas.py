from pydantic import BaseModel, EmailStr, ConfigDict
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

class UsuarioCreate(UsuarioBase):
    password: str

class UsuarioUpdate(BaseModel):
    username: Optional[str] = None
    rol: Optional[str] = None
    password: Optional[str] = None
    is_active: Optional[bool] = None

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
    pass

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

# --- Cita Schemas ---
class CitaBase(BaseModel):
    fecha_hora: datetime
    motivo: str
    mascota_id: int

class CitaCreate(CitaBase):
    pass

class Cita(CitaBase):
    id: int
    estado: str
    motivo_cancelacion: Optional[str] = None
    class Config:
        from_attributes = True

class CitaConMascota(CitaBase):
    id: int
    estado: str
    motivo_cancelacion: Optional[str] = None
    mascota_nombre: str
    model_config = ConfigDict(from_attributes=True)

class CancelarCitaRequest(BaseModel):
    motivo_cancelacion: str

class ReprogramarCitaRequest(BaseModel):
    fecha_hora: datetime
    motivo: Optional[str] = None

# --- Producto Schemas ---
class ProductoBase(BaseModel):
    codigo: str
    codigo_barra: Optional[str] = None
    nombre: str
    descripcion: Optional[str] = None
    precio: float
    stock: int
    stock_minimo: int
    proveedor_id: Optional[int] = None
    imagen: Optional[str] = None

class ProductoCreate(ProductoBase):
    pass

class Producto(ProductoBase):
    id: int
    proveedor_nombre: Optional[str] = None
    class Config:
        from_attributes = True

# --- Proveedor Schemas ---
class ProveedorBase(BaseModel):
    ruc: str
    nombre: str
    telefono: Optional[str] = None
    direccion: Optional[str] = None
    email: Optional[str] = None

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

class IngresoDetalle(BaseModel):
    id: int
    producto_id: int
    cantidad: int
    precio_unitario: float
    subtotal: float
    producto_nombre: Optional[str] = None
    model_config = ConfigDict(from_attributes=True)

class IngresoCreate(BaseModel):
    proveedor_id: int
    tipo_pago: str = "Contado"
    numero_factura: Optional[str] = None
    detalles: List[IngresoDetalleCreate]

class Ingreso(BaseModel):
    id: int
    fecha: datetime
    proveedor_id: int
    tipo_pago: str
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

class VentaCreate(VentaBase):
    detalles: List[DetalleVentaCreate]

class Venta(VentaBase):
    id: int
    fecha: datetime
    total: float
    estado: str = "Pendiente"
    codigo_recojo: Optional[str] = None
    cliente_nombre: Optional[str] = None
    detalles: List[DetalleVenta]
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
