from fastapi import FastAPI, Depends, HTTPException, status, Request
from fastapi.security import OAuth2PasswordRequestForm
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from sqlalchemy import func
from datetime import timedelta, date
from database import SessionLocal, engine
import models, schemas, auth
from typing import List
import os
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
from dotenv import load_dotenv

load_dotenv() # Load variables from .env if present

# Ensure DB tables are created (fallback if Alembic wasn't used)
models.Base.metadata.create_all(bind=engine)

limiter = Limiter(key_func=get_remote_address)
app = FastAPI(title="Sirbull Pet API")
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# Configure CORS
origins = os.getenv("CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173").split(",")

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configure Security Headers Middleware
@app.middleware("http")
async def security_headers_middleware(request: Request, call_next):
    response = await call_next(request)
    response.headers["Strict-Transport-Security"] = "max-age=63072000; includeSubDomains; preload"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Content-Security-Policy"] = "default-src 'self'; img-src 'self' https: data:; style-src 'self' 'unsafe-inline'; script-src 'self'"
    return response

# Configure Audit Middleware
@app.middleware("http")
async def audit_log_middleware(request: Request, call_next):
    if request.method in ["POST", "PUT", "DELETE"] and request.url.path.startswith("/api/"):
        response = await call_next(request)
        if response.status_code < 400:
            auth_header = request.headers.get("Authorization")
            if auth_header and auth_header.startswith("Bearer "):
                token = auth_header.split(" ")[1]
                try:
                    from jose import jwt
                    payload = jwt.decode(token, auth.SECRET_KEY, algorithms=[auth.ALGORITHM])
                    username = payload.get("sub")
                    if username:
                        db = SessionLocal()
                        user = db.query(models.Usuario).filter(models.Usuario.username == username).first()
                        if user:
                            audit = models.Auditoria(
                                usuario_id=user.id,
                                accion=request.method,
                                endpoint=request.url.path,
                                detalle="Ejecución desde middleware"
                            )
                            db.add(audit)
                            db.commit()
                        db.close()
                except Exception as e:
                    print(f"[Audit Error] {e}")
        return response
    return await call_next(request)

# Dependency to get DB session
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

@app.get("/")
def read_root():
    return {"message": "Sirbull Pet API - Online"}

@app.post("/token", response_model=schemas.Token)
@limiter.limit("5/minute")
def login_for_access_token(request: Request, form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    user = db.query(models.Usuario).filter(models.Usuario.username == form_data.username).first()
    if not user or not auth.verify_password(form_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    access_token_expires = timedelta(minutes=auth.ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = auth.create_access_token(
        data={"sub": user.username, "rol": user.rol.value}, expires_delta=access_token_expires
    )
    
    try:
        audit = models.Auditoria(usuario_id=user.id, accion="LOGIN", endpoint="/token", detalle="Inicio de sesión exitoso")
        db.add(audit)
        db.commit()
    except Exception:
        db.rollback()
        
    return {"access_token": access_token, "token_type": "bearer"}

@app.get("/api/stats")
def get_stats(db: Session = Depends(get_db), current_user: models.Usuario = Depends(auth.require_roles(["Administrador", "Veterinario"]))):
    hoy = date.today()
    citas_hoy = db.query(models.Cita).filter(func.date(models.Cita.fecha_hora) == hoy).count()
    
    # Contar citas futuras (o de hoy) con estado Programada (esto incluye vacunas y otras)
    vacunas_pendientes = db.query(models.Cita).filter(
        func.date(models.Cita.fecha_hora) >= hoy,
        models.Cita.estado == models.EstadoCita.PROGRAMADA
    ).count()
    
    alertas_stock = db.query(models.Producto).filter(models.Producto.stock <= models.Producto.stock_minimo).count()
    
    return {
        "citas_hoy": citas_hoy,
        "vacunas_pendientes": vacunas_pendientes,
        "alertas_stock": alertas_stock
    }

@app.get("/api/citas/proximas")
def get_proximas_citas(db: Session = Depends(get_db), current_user: models.Usuario = Depends(auth.require_roles(["Administrador", "Veterinario", "Recepcionista"]))):
    citas = db.query(models.Cita).all()
    result = []
    for cita in citas:
        result.append({
            "id": cita.id,
            "hora": "10:00 AM", # Mocking time formatting
            "mascota": f"{cita.mascota.nombre} ({cita.mascota.especie})",
            "propietario": cita.mascota.propietario.nombre,
            "motivo": cita.motivo or "Consulta General",
            "estado": cita.estado.value
        })
    return result

# --- Citas CRUD ---

@app.get("/api/citas", response_model=List[schemas.Cita])
def read_citas(skip: int = 0, limit: int = 100, db: Session = Depends(get_db), current_user: models.Usuario = Depends(auth.require_roles(["Administrador", "Veterinario", "Recepcionista"]))):
    return db.query(models.Cita).offset(skip).limit(limit).all()

@app.post("/api/citas", response_model=schemas.Cita)
def create_cita(cita: schemas.CitaCreate, db: Session = Depends(get_db), current_user: models.Usuario = Depends(auth.require_roles(["Administrador", "Veterinario", "Recepcionista", "Cliente"]))):
    if current_user.rol == models.RolEnum.CLIENTE:
        cliente = db.query(models.Cliente).filter(models.Cliente.usuario_id == current_user.id).first()
        if not cliente:
            raise HTTPException(status_code=403, detail="No existe un perfil de cliente asociado a este usuario")
        mascota = db.query(models.Mascota).filter(models.Mascota.id == cita.mascota_id, models.Mascota.cliente_id == cliente.id).first()
        if not mascota:
            raise HTTPException(status_code=403, detail="No tienes permiso para agendar citas para mascotas que no te pertenecen")
            
    db_cita = models.Cita(**cita.model_dump(), estado=models.EstadoCita.PROGRAMADA)
    db.add(db_cita)
    db.commit()
    db.refresh(db_cita)
    return db_cita

@app.put("/api/citas/{cita_id}/estado", response_model=schemas.Cita)
def update_cita_estado(cita_id: int, estado: str, db: Session = Depends(get_db), current_user: models.Usuario = Depends(auth.require_roles(["Administrador", "Veterinario", "Recepcionista"]))):
    db_cita = db.query(models.Cita).filter(models.Cita.id == cita_id).first()
    if not db_cita:
        raise HTTPException(status_code=404, detail="Cita no encontrada")
    db_cita.estado = getattr(models.EstadoCita, estado.upper())
    db.commit()
    db.refresh(db_cita)
    return db_cita

@app.delete("/api/citas/{cita_id}")
def delete_cita(cita_id: int, db: Session = Depends(get_db), current_user: models.Usuario = Depends(auth.require_roles(["Administrador", "Veterinario"]))):
    db_cita = db.query(models.Cita).filter(models.Cita.id == cita_id).first()
    if not db_cita:
        raise HTTPException(status_code=404, detail="Cita no encontrada")
    db.delete(db_cita)
    db.commit()
    return {"detail": "Cita eliminada"}

# --- Clientes y Mascotas CRUD ---

@app.get("/api/clientes", response_model=List[schemas.Cliente])
def read_clientes(skip: int = 0, limit: int = 100, db: Session = Depends(get_db), current_user: models.Usuario = Depends(auth.require_roles(["Administrador", "Veterinario", "Recepcionista"]))):
    clientes = db.query(models.Cliente).offset(skip).limit(limit).all()
    return clientes

@app.post("/api/clientes", response_model=schemas.Cliente)
def create_cliente(cliente: schemas.ClienteCreate, db: Session = Depends(get_db), current_user: models.Usuario = Depends(auth.require_roles(["Administrador", "Veterinario", "Recepcionista"]))):
    try:
        db_cliente = models.Cliente(**cliente.model_dump())
        db.add(db_cliente)
        db.commit()
        db.refresh(db_cliente)
        return db_cliente
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=400, detail="El DNI o Teléfono ya está registrado")

@app.delete("/api/clientes/{cliente_id}")
def delete_cliente(cliente_id: int, db: Session = Depends(get_db), current_user: models.Usuario = Depends(auth.require_roles(["Administrador"]))):
    db_cliente = db.query(models.Cliente).filter(models.Cliente.id == cliente_id).first()
    if not db_cliente:
        raise HTTPException(status_code=404, detail="Cliente no encontrado")
    db.delete(db_cliente)
    db.commit()
    return {"detail": "Cliente eliminado"}

@app.post("/api/clientes/{cliente_id}/mascotas", response_model=schemas.Mascota)
def create_mascota_for_cliente(cliente_id: int, mascota: schemas.MascotaCreate, db: Session = Depends(get_db), current_user: models.Usuario = Depends(auth.require_roles(["Administrador", "Veterinario", "Recepcionista"]))):
    db_cliente = db.query(models.Cliente).filter(models.Cliente.id == cliente_id).first()
    if not db_cliente:
        raise HTTPException(status_code=404, detail="Cliente no encontrado")
    
    db_mascota = models.Mascota(**mascota.model_dump(), cliente_id=cliente_id)
    db.add(db_mascota)
    db.commit()
    db.refresh(db_mascota)
    return db_mascota

@app.get("/api/mascotas", response_model=List[schemas.Mascota])
def read_mascotas(skip: int = 0, limit: int = 100, db: Session = Depends(get_db), current_user: models.Usuario = Depends(auth.require_roles(["Administrador", "Veterinario", "Recepcionista", "Cliente"]))):
    if current_user.rol == models.RolEnum.CLIENTE:
        return db.query(models.Mascota).join(models.Cliente).filter(models.Cliente.usuario_id == current_user.id).offset(skip).limit(limit).all()
    mascotas = db.query(models.Mascota).offset(skip).limit(limit).all()
    return mascotas

@app.put("/api/mascotas/{mascota_id}/foto", response_model=schemas.Mascota)
def update_mascota_foto(mascota_id: int, req: schemas.FotoRequest, db: Session = Depends(get_db), current_user: models.Usuario = Depends(auth.require_roles(["Administrador", "Veterinario", "Recepcionista", "Cliente"]))):
    db_mascota = db.query(models.Mascota).filter(models.Mascota.id == mascota_id).first()
    if not db_mascota:
        raise HTTPException(status_code=404, detail="Mascota no encontrada")
    
    if current_user.rol == models.RolEnum.CLIENTE:
        cliente = db.query(models.Cliente).filter(models.Cliente.usuario_id == current_user.id).first()
        if not cliente or db_mascota.cliente_id != cliente.id:
            raise HTTPException(status_code=403, detail="No puedes modificar una mascota que no te pertenece")
            
    db_mascota.foto_url = req.foto_base64
    db.commit()
    db.refresh(db_mascota)
    return db_mascota

# --- Inventario (Productos) CRUD ---

@app.get("/api/productos", response_model=List[schemas.Producto])
def read_productos(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    return db.query(models.Producto).offset(skip).limit(limit).all()

@app.post("/api/productos", response_model=schemas.Producto)
def create_producto(producto: schemas.ProductoCreate, db: Session = Depends(get_db), current_user: models.Usuario = Depends(auth.require_roles(["Administrador"]))):
    db_producto = models.Producto(**producto.model_dump())
    db.add(db_producto)
    db.commit()
    db.refresh(db_producto)
    return db_producto

@app.put("/api/productos/{producto_id}/stock", response_model=schemas.Producto)
def update_producto_stock(producto_id: int, cantidad: int, operacion: str = "sumar", db: Session = Depends(get_db), current_user: models.Usuario = Depends(auth.require_roles(["Administrador"]))):
    db_producto = db.query(models.Producto).filter(models.Producto.id == producto_id).first()
    if not db_producto:
        raise HTTPException(status_code=404, detail="Producto no encontrado")
    
    if operacion == "restar":
        if db_producto.stock < cantidad:
            raise HTTPException(status_code=400, detail="Stock insuficiente")
        db_producto.stock -= cantidad
    else:
        db_producto.stock += cantidad
        
    db.commit()
    db.refresh(db_producto)
    return db_producto

@app.delete("/api/productos/{producto_id}")
def delete_producto(producto_id: int, db: Session = Depends(get_db), current_user: models.Usuario = Depends(auth.require_roles(["Administrador"]))):
    db_producto = db.query(models.Producto).filter(models.Producto.id == producto_id).first()
    if not db_producto:
        raise HTTPException(status_code=404, detail="Producto no encontrado")
    db.delete(db_producto)
    db.commit()
    return {"detail": "Producto eliminado"}

# --- Ventas CRUD ---
@app.post("/api/ventas", response_model=schemas.Venta)
def create_venta(venta: schemas.VentaCreate, db: Session = Depends(get_db), current_user: models.Usuario = Depends(auth.require_roles(["Administrador", "Recepcionista", "Cliente"]))):
    # Si es cliente, sobreescribir cliente_id
    if current_user.rol == models.RolEnum.CLIENTE:
        cliente = db.query(models.Cliente).filter(models.Cliente.usuario_id == current_user.id).first()
        if not cliente:
            raise HTTPException(status_code=400, detail="Cliente no encontrado")
        venta.cliente_id = cliente.id

    # Calculate total and check stock
    total = 0.0
    for det in venta.detalles:
        prod = db.query(models.Producto).filter(models.Producto.id == det.producto_id).first()
        if not prod or prod.stock < det.cantidad:
            db.rollback()
            raise HTTPException(status_code=400, detail=f"Stock insuficiente para el producto ID {det.producto_id}")
        prod.stock -= det.cantidad
        total += det.cantidad * det.precio_unitario

    db_venta = models.Venta(cliente_id=venta.cliente_id, metodo_pago=venta.metodo_pago, total=total)
    db.add(db_venta)
    db.flush()

    for det in venta.detalles:
        subtotal = det.cantidad * det.precio_unitario
        db_detalle = models.DetalleVenta(
            venta_id=db_venta.id,
            producto_id=det.producto_id,
            cantidad=det.cantidad,
            precio_unitario=det.precio_unitario,
            subtotal=subtotal
        )
        db.add(db_detalle)
    
    db.commit()
    db.refresh(db_venta)
    return db_venta

@app.get("/api/ventas", response_model=List[schemas.Venta])
def read_ventas(skip: int = 0, limit: int = 100, db: Session = Depends(get_db), current_user: models.Usuario = Depends(auth.require_roles(["Administrador", "Veterinario", "Recepcionista"]))):
    return db.query(models.Venta).order_by(models.Venta.fecha.desc()).offset(skip).limit(limit).all()

# --- Vacunas y Recordatorios ---
@app.post("/api/mascotas/{mascota_id}/vacunas", response_model=schemas.Vacuna)
def create_vacuna(mascota_id: int, vacuna: schemas.VacunaCreate, db: Session = Depends(get_db), current_user: models.Usuario = Depends(auth.require_roles(["Administrador", "Veterinario"]))):
    db_vacuna = models.Vacuna(**vacuna.model_dump(), mascota_id=mascota_id, veterinario_id=current_user.id)
    db.add(db_vacuna)
    db.commit()
    db.refresh(db_vacuna)
    return db_vacuna

@app.get("/api/recordatorios")
def get_recordatorios(db: Session = Depends(get_db), current_user: models.Usuario = Depends(auth.require_roles(["Administrador", "Veterinario", "Cliente"]))):
    hoy = date.today()
    limite = hoy + timedelta(days=15)
    
    query = db.query(models.Vacuna).filter(
        models.Vacuna.proxima_dosis != None,
        models.Vacuna.proxima_dosis <= limite
    )
    
    if current_user.rol == models.RolEnum.CLIENTE:
        query = query.join(models.Mascota).join(models.Cliente).filter(models.Cliente.usuario_id == current_user.id)
        
    vacunas_proximas = query.all()
    
    resultados = []
    for v in vacunas_proximas:
        resultados.append({
            "vacuna_id": v.id,
            "tipo": v.tipo,
            "proxima_dosis": v.proxima_dosis,
            "mascota_nombre": v.mascota.nombre,
            "cliente_nombre": v.mascota.propietario.nombre,
            "cliente_telefono": v.mascota.propietario.telefono
        })
    resultados.sort(key=lambda x: x["proxima_dosis"])
    return resultados

# --- Reportes y Gráficos (Phase 6) ---
from typing import Optional
from sqlalchemy import desc

@app.get("/api/reportes/ventas")
def reporte_ventas(fecha_inicio: Optional[str] = None, fecha_fin: Optional[str] = None, db: Session = Depends(get_db), current_user: models.Usuario = Depends(auth.require_roles(["Administrador", "Veterinario"]))):
    query = db.query(
        func.date(models.Venta.fecha).label('fecha'),
        func.sum(models.Venta.total).label('total_ventas')
    )
    if fecha_inicio:
        query = query.filter(models.Venta.fecha >= fecha_inicio)
    if fecha_fin:
        query = query.filter(models.Venta.fecha <= fecha_fin)
    
    resultados = query.group_by(func.date(models.Venta.fecha)).order_by(func.date(models.Venta.fecha)).all()
    return [{"fecha": r[0], "total": r[1]} for r in resultados]

@app.get("/api/reportes/productos")
def reporte_productos(fecha_inicio: Optional[str] = None, fecha_fin: Optional[str] = None, db: Session = Depends(get_db), current_user: models.Usuario = Depends(auth.require_roles(["Administrador", "Veterinario"]))):
    query = db.query(
        models.Producto.nombre,
        func.sum(models.DetalleVenta.cantidad).label('cantidad_vendida')
    ).join(models.DetalleVenta.producto).join(models.DetalleVenta.venta)
    
    if fecha_inicio:
        query = query.filter(models.Venta.fecha >= fecha_inicio)
    if fecha_fin:
        query = query.filter(models.Venta.fecha <= fecha_fin)
        
    resultados = query.group_by(models.Producto.id).order_by(desc('cantidad_vendida')).limit(10).all()
    return [{"nombre": r[0], "cantidad": r[1]} for r in resultados]

@app.get("/api/reportes/citas")
def reporte_citas(fecha_inicio: Optional[str] = None, fecha_fin: Optional[str] = None, db: Session = Depends(get_db), current_user: models.Usuario = Depends(auth.require_roles(["Administrador", "Veterinario"]))):
    query = db.query(
        func.strftime('%Y-%m', models.Cita.fecha_hora).label('mes'),
        models.Cita.estado,
        func.count(models.Cita.id).label('cantidad')
    )
    if fecha_inicio:
        query = query.filter(models.Cita.fecha_hora >= fecha_inicio)
    if fecha_fin:
        # Añadir 23:59:59 a fecha_fin si solo es la fecha
        query = query.filter(models.Cita.fecha_hora <= fecha_fin + "T23:59:59")
        
    resultados = query.group_by('mes', models.Cita.estado).all()
    meses_dict = {}
    for r in resultados:
        mes = r[0]
        estado = r[1].value
        cant = r[2]
        if not mes:
            continue
        if mes not in meses_dict:
            meses_dict[mes] = {"mes": mes, "Completada": 0, "Cancelada": 0, "Programada": 0}
        meses_dict[mes][estado] = cant
    
    return sorted(list(meses_dict.values()), key=lambda x: x["mes"])

@app.get("/api/reportes/demografia")
def reporte_demografia(db: Session = Depends(get_db), current_user: models.Usuario = Depends(auth.require_roles(["Administrador", "Veterinario"]))):
    resultados = db.query(
        models.Mascota.especie,
        func.count(models.Mascota.id).label('cantidad')
    ).group_by(models.Mascota.especie).all()
    # Estandarizar especies a mayúsculas para evitar duplicados en la gráfica
    grouped = {}
    for r in resultados:
        esp = r[0].capitalize() if r[0] else 'Desconocida'
        grouped[esp] = grouped.get(esp, 0) + r[1]
    
    return [{"name": k, "value": v} for k, v in grouped.items()]

@app.get("/api/auditoria", response_model=List[schemas.Auditoria])
def get_auditoria(db: Session = Depends(get_db), current_user: models.Usuario = Depends(auth.require_roles(["Administrador"]))):
    return db.query(models.Auditoria).order_by(models.Auditoria.timestamp.desc()).limit(100).all()

@app.post("/api/registro-cliente")
def registrar_cliente(request: schemas.RegistroClienteRequest, db: Session = Depends(get_db)):
    if db.query(models.Usuario).filter(models.Usuario.username == request.username).first():
        raise HTTPException(status_code=400, detail="El usuario ya existe")
    if db.query(models.Cliente).filter((models.Cliente.dni == request.dni) | (models.Cliente.telefono == request.telefono)).first():
        raise HTTPException(status_code=400, detail="DNI o Teléfono ya registrado")
        
    nuevo_usuario = models.Usuario(
        username=request.username,
        hashed_password=auth.get_password_hash(request.password),
        rol=models.RolEnum.CLIENTE
    )
    db.add(nuevo_usuario)
    db.flush()
    
    nuevo_cliente = models.Cliente(
        dni=request.dni,
        nombre=request.nombre,
        telefono=request.telefono,
        email=request.email,
        usuario_id=nuevo_usuario.id
    )
    db.add(nuevo_cliente)
    db.commit()
    return {"detail": "Registro exitoso"}

@app.post("/api/recuperar-password")
def recuperar_password(request: schemas.RecuperarPasswordRequest, db: Session = Depends(get_db)):
    # Buscamos si existe un cliente con ese email
    cliente = db.query(models.Cliente).filter(models.Cliente.email == request.email).first()
    
    # Práctica recomendada de seguridad: Devolver SIEMPRE el mismo mensaje 
    # exista o no el email en la BD, para evitar "Account Enumeration".
    # (Como es mock para la universidad, no enviamos correo real).
    
    return {"detail": "Si el correo está registrado, recibirás un enlace de recuperación."}
