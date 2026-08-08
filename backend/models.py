from sqlalchemy import Column, Integer, String, Boolean, ForeignKey, DateTime, Date, Float, Enum, Text
from sqlalchemy.orm import relationship
import enum
import datetime
from database import Base

class RolEnum(enum.Enum):
    ADMIN = "Administrador"
    VETERINARIO = "Veterinario"
    RECEPCIONISTA = "Recepcionista"
    CLIENTE = "Cliente"

class Usuario(Base):
    __tablename__ = "usuarios"
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, unique=True, index=True)
    hashed_password = Column(String)
    rol = Column(Enum(RolEnum), default=RolEnum.RECEPCIONISTA)
    is_active = Column(Boolean, default=True)

class Cliente(Base):
    __tablename__ = "clientes"
    id = Column(Integer, primary_key=True, index=True)
    dni = Column(String, unique=True, index=True)
    nombre = Column(String)
    telefono = Column(String, unique=True)
    email = Column(String, nullable=True)
    usuario_id = Column(Integer, ForeignKey("usuarios.id"), nullable=True)
    foto_url = Column(String, nullable=True)
    
    usuario = relationship("Usuario")
    mascotas = relationship("Mascota", back_populates="propietario", cascade="all, delete-orphan")

class Mascota(Base):
    __tablename__ = "mascotas"
    id = Column(Integer, primary_key=True, index=True)
    nombre = Column(String, index=True)
    especie = Column(String)
    raza = Column(String, nullable=True)
    fecha_nacimiento = Column(Date, nullable=True)
    foto_url = Column(String, nullable=True)
    activo = Column(Boolean, default=True)
    cliente_id = Column(Integer, ForeignKey("clientes.id"))
    
    propietario = relationship("Cliente", back_populates="mascotas")
    citas = relationship("Cita", back_populates="mascota", cascade="all, delete-orphan")
    consultas = relationship("Consulta", back_populates="mascota")
    vacunas = relationship("Vacuna", back_populates="mascota")

class EstadoCita(enum.Enum):
    PROGRAMADA = "Programada"
    COMPLETADA = "Completada"
    CANCELADA = "Cancelada"

class Cita(Base):
    __tablename__ = "citas"
    id = Column(Integer, primary_key=True, index=True)
    fecha_hora = Column(DateTime)
    motivo = Column(String)
    estado = Column(Enum(EstadoCita), default=EstadoCita.PROGRAMADA)
    motivo_cancelacion = Column(String, nullable=True)
    mascota_id = Column(Integer, ForeignKey("mascotas.id"))
    
    mascota = relationship("Mascota", back_populates="citas")

class Consulta(Base):
    __tablename__ = "consultas"
    id = Column(Integer, primary_key=True, index=True)
    fecha = Column(DateTime, default=datetime.datetime.utcnow)
    diagnostico = Column(String)
    tratamiento = Column(String)
    peso = Column(Float, nullable=True)
    veterinario_id = Column(Integer, ForeignKey("usuarios.id"))
    mascota_id = Column(Integer, ForeignKey("mascotas.id"))
    cita_id = Column(Integer, ForeignKey("citas.id"), nullable=True)
    
    mascota = relationship("Mascota", back_populates="consultas")
    cita = relationship("Cita")

    @property
    def cita_motivo(self):
        return self.cita.motivo if self.cita else None

class Vacuna(Base):
    __tablename__ = "vacunas"
    id = Column(Integer, primary_key=True, index=True)
    tipo = Column(String)
    fecha_aplicacion = Column(Date)
    proxima_dosis = Column(Date, nullable=True)
    producto_id = Column(Integer, ForeignKey("productos.id"), nullable=True)
    intervalo_dias = Column(Integer, nullable=True)
    mascota_id = Column(Integer, ForeignKey("mascotas.id"))
    veterinario_id = Column(Integer, ForeignKey("usuarios.id"))
    
    mascota = relationship("Mascota", back_populates="vacunas")
    producto = relationship("Producto")

    @property
    def producto_nombre(self):
        return self.producto.nombre if self.producto else None

class Proveedor(Base):
    __tablename__ = "proveedores"
    id = Column(Integer, primary_key=True, index=True)
    ruc = Column(String, unique=True, index=True)
    nombre = Column(String)
    telefono = Column(String, nullable=True)
    direccion = Column(String, nullable=True)
    email = Column(String, nullable=True)
    
    productos = relationship("Producto", back_populates="proveedor")
    ingresos = relationship("Ingreso", back_populates="proveedor")

class Producto(Base):
    __tablename__ = "productos"
    id = Column(Integer, primary_key=True, index=True)
    codigo = Column(String, unique=True, index=True)
    codigo_barra = Column(String, nullable=True)
    imagen = Column(Text, nullable=True)
    nombre = Column(String)
    descripcion = Column(String, nullable=True)
    precio = Column(Float)
    stock = Column(Integer, default=0)
    stock_minimo = Column(Integer, default=5)
    proveedor_id = Column(Integer, ForeignKey("proveedores.id"), nullable=True)

    proveedor = relationship("Proveedor", back_populates="productos")

    @property
    def proveedor_nombre(self):
        return self.proveedor.nombre if self.proveedor else None

class Ingreso(Base):
    __tablename__ = "ingresos"
    id = Column(Integer, primary_key=True, index=True)
    fecha = Column(DateTime, default=datetime.datetime.utcnow)
    proveedor_id = Column(Integer, ForeignKey("proveedores.id"))
    tipo_pago = Column(String)
    numero_factura = Column(String, nullable=True)
    total = Column(Float, default=0.0)
    usuario_id = Column(Integer, ForeignKey("usuarios.id"))
    
    proveedor = relationship("Proveedor", back_populates="ingresos")
    detalles = relationship("IngresoDetalle", back_populates="ingreso", cascade="all, delete-orphan")

    @property
    def proveedor_nombre(self):
        return self.proveedor.nombre if self.proveedor else None

class IngresoDetalle(Base):
    __tablename__ = "ingresos_detalle"
    id = Column(Integer, primary_key=True, index=True)
    ingreso_id = Column(Integer, ForeignKey("ingresos.id"))
    producto_id = Column(Integer, ForeignKey("productos.id"))
    cantidad = Column(Integer)
    precio_unitario = Column(Float)
    subtotal = Column(Float)
    
    ingreso = relationship("Ingreso", back_populates="detalles")
    producto = relationship("Producto")

    @property
    def producto_nombre(self):
        return self.producto.nombre if self.producto else None

class VentaEstado(enum.Enum):
    PENDIENTE = "Pendiente"
    CONFIRMADA = "Confirmada"
    ENTREGADA = "Entregada"
    CANCELADA = "Cancelada"

class Venta(Base):
    __tablename__ = "ventas"
    id = Column(Integer, primary_key=True, index=True)
    fecha = Column(DateTime, default=datetime.datetime.utcnow)
    cliente_id = Column(Integer, ForeignKey("clientes.id"))
    total = Column(Float, default=0.0)
    metodo_pago = Column(String)
    tipo_comprobante = Column(String, default="Boleta")
    documento_fiscal = Column(String, nullable=True)
    codigo_recojo = Column(String, nullable=True, index=True)
    estado = Column(Enum(VentaEstado), default=VentaEstado.PENDIENTE)
    
    cliente = relationship("Cliente")
    detalles = relationship("DetalleVenta", back_populates="venta", cascade="all, delete-orphan")

    @property
    def cliente_nombre(self):
        return self.cliente.nombre if self.cliente else None

    @property
    def estado_nombre(self):
        return self.estado.value if self.estado else None

class DetalleVenta(Base):
    __tablename__ = "detalles_venta"
    id = Column(Integer, primary_key=True, index=True)
    venta_id = Column(Integer, ForeignKey("ventas.id"))
    producto_id = Column(Integer, ForeignKey("productos.id"))
    cantidad = Column(Integer)
    precio_unitario = Column(Float)
    subtotal = Column(Float)
    
    venta = relationship("Venta", back_populates="detalles")
    producto = relationship("Producto")

    @property
    def producto_nombre(self):
        return self.producto.nombre if self.producto else None

class Auditoria(Base):
    __tablename__ = "auditorias"
    id = Column(Integer, primary_key=True, index=True)
    usuario_id = Column(Integer, ForeignKey("usuarios.id"), nullable=True)
    accion = Column(String)
    endpoint = Column(String)
    resource_id = Column(String, nullable=True)
    timestamp = Column(DateTime, default=datetime.datetime.utcnow)
    detalle = Column(String, nullable=True)
    
    usuario = relationship("Usuario")

class Configuracion(Base):
    __tablename__ = "configuracion"
    clave = Column(String, primary_key=True, index=True)
    valor = Column(String, nullable=True)
