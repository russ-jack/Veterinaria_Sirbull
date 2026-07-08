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
    pass

class Mascota(MascotaBase):
    id: int
    cliente_id: int
    class Config:
        from_attributes = True

# --- Cliente Schemas ---
class ClienteBase(BaseModel):
    dni: str
    nombre: str
    telefono: str
    email: Optional[EmailStr] = None

class ClienteCreate(ClienteBase):
    pass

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

# --- Producto Schemas ---
class ProductoBase(BaseModel):
    codigo: str
    nombre: str
    descripcion: Optional[str] = None
    precio: float
    stock: int
    stock_minimo: int
    proveedor_id: Optional[int] = None

class ProductoCreate(ProductoBase):
    pass

class Producto(ProductoBase):
    id: int
    class Config:
        from_attributes = True

# --- Vacuna Schemas ---
class VacunaBase(BaseModel):
    tipo: str
    fecha_aplicacion: date
    proxima_dosis: Optional[date] = None

class VacunaCreate(VacunaBase):
    pass

class Vacuna(VacunaBase):
    id: int
    mascota_id: int
    veterinario_id: int
    model_config = ConfigDict(from_attributes=True)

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
    model_config = ConfigDict(from_attributes=True)

class VentaBase(BaseModel):
    cliente_id: int
    metodo_pago: str

class VentaCreate(VentaBase):
    detalles: List[DetalleVentaCreate]

class Venta(VentaBase):
    id: int
    fecha: datetime
    total: float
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
