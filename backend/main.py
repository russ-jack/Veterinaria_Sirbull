from fastapi import FastAPI, Depends, HTTPException, status, Request
from fastapi.security import OAuth2PasswordRequestForm
from fastapi.middleware.cors import CORSMiddleware
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.responses import JSONResponse
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from sqlalchemy import func
from datetime import timedelta, date, datetime
try:
    from .database import SessionLocal, engine
except ImportError:
    from database import SessionLocal, engine
import models, schemas, auth
from typing import List, Optional
import os
import json
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
from dotenv import load_dotenv

load_dotenv() # Load variables from .env if present

# Ensure DB tables are created (fallback if Alembic wasn't used)
models.Base.metadata.create_all(bind=engine)

def _migrate_schema():
    from sqlalchemy import inspect, text
    inspector = inspect(engine)
    if "vacunas" in inspector.get_table_names():
        cols = {c["name"] for c in inspector.get_columns("vacunas")}
        with engine.begin() as conn:
            if "producto_id" not in cols:
                conn.execute(text("ALTER TABLE vacunas ADD COLUMN producto_id INTEGER"))
            if "intervalo_dias" not in cols:
                conn.execute(text("ALTER TABLE vacunas ADD COLUMN intervalo_dias INTEGER"))
    if "consultas" in inspector.get_table_names():
        cols = {c["name"] for c in inspector.get_columns("consultas")}
        with engine.begin() as conn:
            if "cita_id" not in cols:
                conn.execute(text("ALTER TABLE consultas ADD COLUMN cita_id INTEGER"))
    if "proveedores" in inspector.get_table_names():
        cols = {c["name"] for c in inspector.get_columns("proveedores")}
        with engine.begin() as conn:
            if "direccion" not in cols:
                conn.execute(text("ALTER TABLE proveedores ADD COLUMN direccion VARCHAR"))
            if "email" not in cols:
                conn.execute(text("ALTER TABLE proveedores ADD COLUMN email VARCHAR"))
    if "productos" in inspector.get_table_names():
        cols = {c["name"] for c in inspector.get_columns("productos")}
        with engine.begin() as conn:
            if "codigo_barra" not in cols:
                conn.execute(text("ALTER TABLE productos ADD COLUMN codigo_barra VARCHAR"))
            if "imagen" not in cols:
                conn.execute(text("ALTER TABLE productos ADD COLUMN imagen TEXT"))
    if "mascotas" in inspector.get_table_names():
        cols = {c["name"] for c in inspector.get_columns("mascotas")}
        with engine.begin() as conn:
            if "activo" not in cols:
                conn.execute(text("ALTER TABLE mascotas ADD COLUMN activo BOOLEAN DEFAULT 1"))
                conn.execute(text("UPDATE mascotas SET activo = 1 WHERE activo IS NULL"))
    if "ventas" in inspector.get_table_names():
        cols = {c["name"] for c in inspector.get_columns("ventas")}
        with engine.begin() as conn:
            if "tipo_comprobante" not in cols:
                conn.execute(text("ALTER TABLE ventas ADD COLUMN tipo_comprobante VARCHAR"))
            if "codigo_recojo" not in cols:
                conn.execute(text("ALTER TABLE ventas ADD COLUMN codigo_recojo VARCHAR"))
            if "estado" not in cols:
                conn.execute(text("ALTER TABLE ventas ADD COLUMN estado VARCHAR"))
            if "documento_fiscal" not in cols:
                conn.execute(text("ALTER TABLE ventas ADD COLUMN documento_fiscal VARCHAR"))
            conn.execute(text("UPDATE ventas SET tipo_comprobante = 'Boleta' WHERE tipo_comprobante IS NULL"))
            conn.execute(text("UPDATE ventas SET estado = 'PENDIENTE' WHERE estado IS NULL"))
            conn.execute(text("UPDATE ventas SET codigo_recojo = 'SRB-' || UPPER(HEX(RANDOMBLOB(3))) WHERE codigo_recojo IS NULL"))
    if "clientes" in inspector.get_table_names():
        cols = {c["name"] for c in inspector.get_columns("clientes")}
        with engine.begin() as conn:
            if "foto_url" not in cols:
                conn.execute(text("ALTER TABLE clientes ADD COLUMN foto_url TEXT"))

_migrate_schema()

limiter = Limiter(key_func=get_remote_address)
app = FastAPI(title="Sirbull Pet API")
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# Configure CORS
origins = os.getenv("CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173,http://localhost:4173,http://127.0.0.1:4173").split(",")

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
    try:
        response = await call_next(request)
    except Exception as exc:
        # Return a plain error response; CORS middleware will still add headers
        return JSONResponse(status_code=500, content={"detail": "Internal Server Error"})
    response.headers["Strict-Transport-Security"] = "max-age=63072000; includeSubDomains; preload"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Content-Security-Policy"] = "default-src 'self'; img-src 'self' https: data:; style-src 'self' 'unsafe-inline'; script-src 'self'"
    # Add CORS headers
    origin = request.headers.get("origin")
    if origin in origins:
        response.headers["Access-Control-Allow-Origin"] = origin
        response.headers["Access-Control-Allow-Credentials"] = "true"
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
                        try:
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
                        except Exception as e:
                            db.rollback()
                            print(f"[Audit Error] {e}")
                        finally:
                            db.close()
                except Exception as e:
                    print(f"[Audit Error] {e}")
        return response
    return await call_next(request)

# Exception handlers to ensure JSON responses with CORS
@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(request: Request, exc: StarletteHTTPException):
    origin = request.headers.get("origin")
    headers = {}
    if origin in origins:
        headers["Access-Control-Allow-Origin"] = origin
        headers["Access-Control-Allow-Credentials"] = "true"
    return JSONResponse(
        status_code=exc.status_code,
        content={"detail": exc.detail},
        headers=headers,
    )

@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    origin = request.headers.get("origin")
    headers = {}
    if origin in origins:
        headers["Access-Control-Allow-Origin"] = origin
        headers["Access-Control-Allow-Credentials"] = "true"
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={"detail": exc.errors()},
        headers=headers,
    )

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
    if not user or not user.is_active or not auth.verify_password(form_data.password, user.hashed_password):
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

    cfg = get_horarios(db)
    duracion = cfg["duracion_min"]
    conflict = db.query(models.Cita).filter(
        models.Cita.fecha_hora >= cita.fecha_hora - timedelta(minutes=duracion - 1),
        models.Cita.fecha_hora < cita.fecha_hora + timedelta(minutes=duracion),
        models.Cita.estado != models.EstadoCita.CANCELADA
    ).first()
    if conflict:
        raise HTTPException(status_code=409, detail="Ese horario ya está ocupado por otra cita. Elige otra hora.")

    db_cita = models.Cita(**cita.model_dump(), estado=models.EstadoCita.PROGRAMADA)
    db.add(db_cita)
    db.commit()
    db.refresh(db_cita)
    return db_cita

@app.put("/api/citas/{cita_id}/reprogramar", response_model=schemas.Cita)
def reprogramar_cita(cita_id: int, payload: schemas.ReprogramarCitaRequest, db: Session = Depends(get_db), current_user: models.Usuario = Depends(auth.require_roles(["Administrador", "Veterinario", "Recepcionista", "Cliente"]))):
    db_cita = db.query(models.Cita).filter(models.Cita.id == cita_id).first()
    if not db_cita:
        raise HTTPException(status_code=404, detail="Cita no encontrada")

    if current_user.rol == models.RolEnum.CLIENTE:
        cliente = db.query(models.Cliente).filter(models.Cliente.usuario_id == current_user.id).first()
        if not cliente:
            raise HTTPException(status_code=403, detail="No existe un perfil de cliente asociado a este usuario")
        mascota = db.query(models.Mascota).filter(models.Mascota.id == db_cita.mascota_id, models.Mascota.cliente_id == cliente.id).first()
        if not mascota:
            raise HTTPException(status_code=403, detail="No tienes permiso para reprogramar esta cita")

    if db_cita.estado == models.EstadoCita.CANCELADA:
        raise HTTPException(status_code=400, detail="No puedes reprogramar una cita cancelada")

    cfg = get_horarios(db)
    duracion = cfg["duracion_min"]
    conflict = db.query(models.Cita).filter(
        models.Cita.id != cita_id,
        models.Cita.fecha_hora >= payload.fecha_hora - timedelta(minutes=duracion - 1),
        models.Cita.fecha_hora < payload.fecha_hora + timedelta(minutes=duracion),
        models.Cita.estado != models.EstadoCita.CANCELADA
    ).first()
    if conflict:
        raise HTTPException(status_code=409, detail="Ese horario ya está ocupado por otra cita. Elige otra hora.")

    db_cita.fecha_hora = payload.fecha_hora
    if payload.motivo:
        db_cita.motivo = payload.motivo
    db.commit()
    db.refresh(db_cita)
    return db_cita

@app.get("/api/citas/mias", response_model=List[schemas.CitaConMascota])
def read_citas_propias(skip: int = 0, limit: int = 100, db: Session = Depends(get_db), current_user: models.Usuario = Depends(auth.require_roles(["Cliente"]))):
    cliente = db.query(models.Cliente).filter(models.Cliente.usuario_id == current_user.id).first()
    if not cliente:
        raise HTTPException(status_code=404, detail="No existe un perfil de cliente asociado a este usuario")

    citas = db.query(models.Cita).join(models.Mascota).filter(
        models.Mascota.cliente_id == cliente.id
    ).order_by(models.Cita.fecha_hora.desc()).offset(skip).limit(limit).all()

    resultados = []
    for c in citas:
        resultados.append({
            "id": c.id,
            "fecha_hora": c.fecha_hora,
            "motivo": c.motivo,
            "estado": c.estado.value if hasattr(c.estado, "value") else c.estado,
            "motivo_cancelacion": c.motivo_cancelacion,
            "mascota_id": c.mascota_id,
            "mascota_nombre": c.mascota.nombre,
        })
    return resultados

@app.put("/api/citas/{cita_id}/cancelar", response_model=schemas.Cita)
def cancelar_cita_cliente(cita_id: int, req: schemas.CancelarCitaRequest, db: Session = Depends(get_db), current_user: models.Usuario = Depends(auth.require_roles(["Cliente"]))):
    cliente = db.query(models.Cliente).filter(models.Cliente.usuario_id == current_user.id).first()
    if not cliente:
        raise HTTPException(status_code=404, detail="No existe un perfil de cliente asociado a este usuario")

    db_cita = db.query(models.Cita).filter(models.Cita.id == cita_id).first()
    if not db_cita:
        raise HTTPException(status_code=404, detail="Cita no encontrada")
    if db_cita.mascota.cliente_id != cliente.id:
        raise HTTPException(status_code=403, detail="No tienes permiso para cancelar esta cita")

    db_cita.estado = models.EstadoCita.CANCELADA
    db_cita.motivo_cancelacion = req.motivo_cancelacion
    db.commit()
    db.refresh(db_cita)
    return db_cita

@app.put("/api/citas/{cita_id}/estado", response_model=schemas.Cita)
def update_cita_estado(cita_id: int, estado: str, motivo_cancelacion: Optional[str] = None, db: Session = Depends(get_db), current_user: models.Usuario = Depends(auth.require_roles(["Administrador", "Veterinario", "Recepcionista"]))):
    db_cita = db.query(models.Cita).filter(models.Cita.id == cita_id).first()
    if not db_cita:
        raise HTTPException(status_code=404, detail="Cita no encontrada")
    nuevo_estado = getattr(models.EstadoCita, estado.upper())
    if nuevo_estado == models.EstadoCita.CANCELADA and not (motivo_cancelacion or "").strip():
        raise HTTPException(status_code=400, detail="Debe indicar el motivo de cancelación")
    db_cita.estado = nuevo_estado
    if nuevo_estado == models.EstadoCita.CANCELADA:
        db_cita.motivo_cancelacion = motivo_cancelacion.strip()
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

# --- Horarios de Atención y Disponibilidad ---

DEFAULT_HORARIOS = {"dias": [1, 2, 3, 4, 5, 6], "hora_inicio": "09:00", "hora_fin": "18:00", "duracion_min": 30}
CLAVE_HORARIOS = "horarios"

def get_horarios(db: Session) -> dict:
    row = db.query(models.Configuracion).filter(models.Configuracion.clave == CLAVE_HORARIOS).first()
    if not row or not row.valor:
        return dict(DEFAULT_HORARIOS)
    try:
        data = json.loads(row.valor)
        merged = dict(DEFAULT_HORARIOS)
        merged.update(data)
        return merged
    except Exception:
        return dict(DEFAULT_HORARIOS)

def save_horarios(db: Session, config: dict):
    row = db.query(models.Configuracion).filter(models.Configuracion.clave == CLAVE_HORARIOS).first()
    if row:
        row.valor = json.dumps(config)
    else:
        db.add(models.Configuracion(clave=CLAVE_HORARIOS, valor=json.dumps(config)))
    db.commit()

@app.get("/api/configuracion/horarios")
def read_horarios_atencion(db: Session = Depends(get_db), current_user: models.Usuario = Depends(auth.require_roles(["Administrador", "Veterinario", "Recepcionista", "Cliente"]))):
    return get_horarios(db)

@app.put("/api/configuracion/horarios")
def update_horarios_atencion(config: schemas.HorarioConfig, db: Session = Depends(get_db), current_user: models.Usuario = Depends(auth.require_roles(["Administrador", "Veterinario", "Recepcionista"]))):
    for d in config.dias:
        if d not in range(1, 8):
            raise HTTPException(status_code=400, detail="Día inválido (usa 1=Lunes ... 7=Domingo)")
    if not config.hora_inicio or not config.hora_fin or config.hora_inicio >= config.hora_fin:
        raise HTTPException(status_code=400, detail="La hora de inicio debe ser anterior a la hora de fin")
    if config.duracion_min not in [15, 30, 60]:
        raise HTTPException(status_code=400, detail="La duración del turno debe ser 15, 30 o 60 minutos")
    save_horarios(db, config.model_dump())
    return get_horarios(db)

@app.get("/api/citas/disponibilidad", response_model=schemas.DisponibilidadDia)
def get_disponibilidad_dia(fecha: date, db: Session = Depends(get_db), current_user: models.Usuario = Depends(auth.require_roles(["Administrador", "Veterinario", "Recepcionista", "Cliente"]))):
    cfg = get_horarios(db)
    iso_dia = fecha.isoweekday()

    if iso_dia not in cfg["dias"]:
        return {"fecha": fecha, "dia": iso_dia, "disponible": False, "horarios": []}

    citas_dia = db.query(models.Cita).filter(
        func.date(models.Cita.fecha_hora) == fecha,
        models.Cita.estado != models.EstadoCita.CANCELADA
    ).all()

    inicio = datetime.strptime(cfg["hora_inicio"], "%H:%M").time()
    fin = datetime.strptime(cfg["hora_fin"], "%H:%M").time()
    duracion = cfg["duracion_min"]
    ahora = datetime.now()

    horarios = []
    t = inicio
    while t < fin:
        slot_inicio = datetime.combine(fecha, t)
        slot_fin = slot_inicio + timedelta(minutes=duracion)
        ocupado = slot_inicio < ahora or any(slot_inicio <= c.fecha_hora < slot_fin for c in citas_dia)
        horarios.append({"hora": t.strftime("%H:%M"), "disponible": not ocupado})
        t = (datetime.combine(date.today(), t) + timedelta(minutes=duracion)).time()

    return {"fecha": fecha, "dia": iso_dia, "disponible": True, "horarios": horarios}

# --- Clientes y Mascotas CRUD ---

@app.get("/api/clientes/me", response_model=schemas.Cliente)
def read_cliente_actual(db: Session = Depends(get_db), current_user: models.Usuario = Depends(auth.require_roles(["Cliente"]))):
    cliente = db.query(models.Cliente).filter(models.Cliente.usuario_id == current_user.id).first()
    if not cliente:
        raise HTTPException(status_code=404, detail="No existe un perfil de cliente asociado a este usuario")
    return cliente

@app.get("/api/clientes", response_model=List[schemas.Cliente])
def read_clientes(skip: int = 0, limit: int = 100, db: Session = Depends(get_db), current_user: models.Usuario = Depends(auth.require_roles(["Administrador", "Veterinario", "Recepcionista"]))):
    clientes = db.query(models.Cliente).offset(skip).limit(limit).all()
    return clientes

@app.post("/api/clientes", response_model=schemas.Cliente)
def create_cliente(cliente: schemas.ClienteCreate, db: Session = Depends(get_db), current_user: models.Usuario = Depends(auth.require_roles(["Administrador", "Veterinario", "Recepcionista"]))):
    try:
        if bool(cliente.username) != bool(cliente.password):
            raise HTTPException(status_code=400, detail="Debe indicar usuario y contraseña para crear la cuenta de acceso")
        db_cliente = models.Cliente(**cliente.model_dump(exclude={'username', 'password'}))
        if cliente.username and cliente.password:
            if db.query(models.Usuario).filter(models.Usuario.username == cliente.username).first():
                raise HTTPException(status_code=400, detail="El usuario ya existe")
            nuevo_usuario = models.Usuario(
                username=cliente.username,
                hashed_password=auth.get_password_hash(cliente.password),
                rol=models.RolEnum.CLIENTE
            )
            db.add(nuevo_usuario)
            db.flush()
            db_cliente.usuario_id = nuevo_usuario.id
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

@app.put("/api/clientes/me/foto", response_model=schemas.Cliente)
def update_cliente_foto(req: schemas.FotoRequest, db: Session = Depends(get_db), current_user: models.Usuario = Depends(auth.require_roles(["Cliente"]))):
    cliente = db.query(models.Cliente).filter(models.Cliente.usuario_id == current_user.id).first()
    if not cliente:
        raise HTTPException(status_code=404, detail="No existe un perfil de cliente asociado a este usuario")
    cliente.foto_url = req.foto_base64
    db.commit()
    db.refresh(cliente)
    return cliente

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

@app.get("/api/mascotas/{mascota_id}/historial", response_model=schemas.HistorialMascota)
def read_historial_mascota(mascota_id: int, db: Session = Depends(get_db), current_user: models.Usuario = Depends(auth.require_roles(["Administrador", "Veterinario", "Recepcionista", "Cliente"]))):
    db_mascota = db.query(models.Mascota).filter(models.Mascota.id == mascota_id).first()
    if not db_mascota:
        raise HTTPException(status_code=404, detail="Mascota no encontrada")

    if current_user.rol == models.RolEnum.CLIENTE:
        cliente = db.query(models.Cliente).filter(models.Cliente.usuario_id == current_user.id).first()
        if not cliente or db_mascota.cliente_id != cliente.id:
            raise HTTPException(status_code=403, detail="No tienes permiso para ver esta mascota")

    vacunas = db.query(models.Vacuna).filter(models.Vacuna.mascota_id == mascota_id).order_by(models.Vacuna.fecha_aplicacion.desc()).all()
    consultas = db.query(models.Consulta).filter(models.Consulta.mascota_id == mascota_id).order_by(models.Consulta.fecha.desc()).all()
    return {"vacunas": vacunas, "consultas": consultas}

@app.post("/api/mascotas/{mascota_id}/consultas", response_model=schemas.Consulta)
def create_consulta(mascota_id: int, consulta: schemas.ConsultaCreate, db: Session = Depends(get_db), current_user: models.Usuario = Depends(auth.require_roles(["Administrador", "Veterinario"]))):
    mascota = db.query(models.Mascota).filter(models.Mascota.id == mascota_id).first()
    if not mascota:
        raise HTTPException(status_code=404, detail="Mascota no encontrada")

    db_consulta = models.Consulta(
        diagnostico=consulta.diagnostico,
        tratamiento=consulta.tratamiento,
        peso=consulta.peso,
        cita_id=consulta.cita_id,
        mascota_id=mascota_id,
        veterinario_id=current_user.id,
    )
    db.add(db_consulta)
    db.commit()
    db.refresh(db_consulta)
    return db_consulta

@app.post("/api/citas/{cita_id}/atender", response_model=schemas.Consulta)
def atender_cita(cita_id: int, consulta: schemas.ConsultaCreate, db: Session = Depends(get_db), current_user: models.Usuario = Depends(auth.require_roles(["Administrador", "Veterinario"]))):
    db_cita = db.query(models.Cita).filter(models.Cita.id == cita_id).first()
    if not db_cita:
        raise HTTPException(status_code=404, detail="Cita no encontrada")
    if db_cita.estado == models.EstadoCita.CANCELADA:
        raise HTTPException(status_code=400, detail="No puedes atender una cita cancelada")
    if db_cita.estado == models.EstadoCita.COMPLETADA:
        ya_atendida = db.query(models.Consulta).filter(models.Consulta.cita_id == cita_id).first()
        if ya_atendida:
            raise HTTPException(status_code=400, detail="Esta cita ya fue atendida")

    db_cita.estado = models.EstadoCita.COMPLETADA
    db_consulta = models.Consulta(
        diagnostico=consulta.diagnostico,
        tratamiento=consulta.tratamiento,
        peso=consulta.peso,
        cita_id=cita_id,
        mascota_id=db_cita.mascota_id,
        veterinario_id=current_user.id,
    )
    db.add(db_consulta)
    db.commit()
    db.refresh(db_consulta)
    return db_consulta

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

@app.put("/api/productos/{producto_id}", response_model=schemas.Producto)
def update_producto(producto_id: int, producto: schemas.ProductoCreate, db: Session = Depends(get_db), current_user: models.Usuario = Depends(auth.require_roles(["Administrador"]))):
    db_producto = db.query(models.Producto).filter(models.Producto.id == producto_id).first()
    if not db_producto:
        raise HTTPException(status_code=404, detail="Producto no encontrado")
    for key, value in producto.model_dump().items():
        setattr(db_producto, key, value)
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

# --- Proveedores CRUD ---
@app.get("/api/proveedores", response_model=List[schemas.Proveedor])
def read_proveedores(skip: int = 0, limit: int = 100, db: Session = Depends(get_db), current_user: models.Usuario = Depends(auth.require_roles(["Administrador", "Veterinario", "Recepcionista"]))):
    return db.query(models.Proveedor).offset(skip).limit(limit).all()

@app.post("/api/proveedores", response_model=schemas.Proveedor)
def create_proveedor(proveedor: schemas.ProveedorCreate, db: Session = Depends(get_db), current_user: models.Usuario = Depends(auth.require_roles(["Administrador"]))):
    db_proveedor = models.Proveedor(**proveedor.model_dump())
    db.add(db_proveedor)
    db.commit()
    db.refresh(db_proveedor)
    return db_proveedor

@app.put("/api/proveedores/{proveedor_id}", response_model=schemas.Proveedor)
def update_proveedor(proveedor_id: int, proveedor: schemas.ProveedorCreate, db: Session = Depends(get_db), current_user: models.Usuario = Depends(auth.require_roles(["Administrador"]))):
    db_proveedor = db.query(models.Proveedor).filter(models.Proveedor.id == proveedor_id).first()
    if not db_proveedor:
        raise HTTPException(status_code=404, detail="Proveedor no encontrado")
    for key, value in proveedor.model_dump().items():
        setattr(db_proveedor, key, value)
    db.commit()
    db.refresh(db_proveedor)
    return db_proveedor

@app.delete("/api/proveedores/{proveedor_id}")
def delete_proveedor(proveedor_id: int, db: Session = Depends(get_db), current_user: models.Usuario = Depends(auth.require_roles(["Administrador"]))):
    db_proveedor = db.query(models.Proveedor).filter(models.Proveedor.id == proveedor_id).first()
    if not db_proveedor:
        raise HTTPException(status_code=404, detail="Proveedor no encontrado")
    db.delete(db_proveedor)
    db.commit()
    return {"detail": "Proveedor eliminado"}

# --- Ingresos de Mercadería (Compras) ---
@app.get("/api/ingresos", response_model=List[schemas.Ingreso])
def read_ingresos(skip: int = 0, limit: int = 100, db: Session = Depends(get_db), current_user: models.Usuario = Depends(auth.require_roles(["Administrador", "Veterinario", "Recepcionista"]))):
    return db.query(models.Ingreso).order_by(models.Ingreso.fecha.desc()).offset(skip).limit(limit).all()

@app.post("/api/ingresos", response_model=schemas.Ingreso)
def create_ingreso(ingreso: schemas.IngresoCreate, db: Session = Depends(get_db), current_user: models.Usuario = Depends(auth.require_roles(["Administrador"]))):
    proveedor = db.query(models.Proveedor).filter(models.Proveedor.id == ingreso.proveedor_id).first()
    if not proveedor:
        raise HTTPException(status_code=404, detail="Proveedor no encontrado")

    total = 0.0
    for det in ingreso.detalles:
        prod = db.query(models.Producto).filter(models.Producto.id == det.producto_id).first()
        if not prod:
            raise HTTPException(status_code=400, detail=f"Producto ID {det.producto_id} no encontrado")
        if det.cantidad <= 0:
            raise HTTPException(status_code=400, detail="La cantidad debe ser mayor a 0")
        prod.stock += det.cantidad
        total += det.cantidad * det.precio_unitario

    db_ingreso = models.Ingreso(
        proveedor_id=ingreso.proveedor_id,
        tipo_pago=ingreso.tipo_pago,
        numero_factura=ingreso.numero_factura,
        total=total,
        usuario_id=current_user.id,
    )
    db.add(db_ingreso)
    db.flush()

    for det in ingreso.detalles:
        subtotal = det.cantidad * det.precio_unitario
        db.add(models.IngresoDetalle(
            ingreso_id=db_ingreso.id,
            producto_id=det.producto_id,
            cantidad=det.cantidad,
            precio_unitario=det.precio_unitario,
            subtotal=subtotal,
        ))

    db.commit()
    db.refresh(db_ingreso)
    return db_ingreso

@app.delete("/api/ingresos/{ingreso_id}")
def delete_ingreso(ingreso_id: int, db: Session = Depends(get_db), current_user: models.Usuario = Depends(auth.require_roles(["Administrador"]))):
    db_ingreso = db.query(models.Ingreso).filter(models.Ingreso.id == ingreso_id).first()
    if not db_ingreso:
        raise HTTPException(status_code=404, detail="Ingreso no encontrado")

    for det in db_ingreso.detalles:
        prod = db.query(models.Producto).filter(models.Producto.id == det.producto_id).first()
        if prod:
            prod.stock = max(0, prod.stock - det.cantidad)

    db.delete(db_ingreso)
    db.commit()
    return {"detail": "Ingreso eliminado y stock revertido"}

# --- Ventas CRUD ---
@app.post("/api/ventas", response_model=schemas.Venta)
def create_venta(venta: schemas.VentaCreate, db: Session = Depends(get_db), current_user: models.Usuario = Depends(auth.require_roles(["Administrador", "Recepcionista", "Cliente"]))):
    # Si es cliente, sobreescribir cliente_id
    if current_user.rol == models.RolEnum.CLIENTE:
        cliente = db.query(models.Cliente).filter(models.Cliente.usuario_id == current_user.id).first()
        if not cliente:
            raise HTTPException(status_code=400, detail="Cliente no encontrado")
        venta.cliente_id = cliente.id

    # Validate comprobante
    if venta.tipo_comprobante not in ["Boleta", "Factura"]:
        raise HTTPException(status_code=400, detail="Tipo de comprobante inválido (Boleta o Factura)")

    # Validate documento fiscal
    doc = (venta.documento_fiscal or "").strip()
    if venta.tipo_comprobante == "Factura":
        if not doc:
            raise HTTPException(status_code=400, detail="Debe indicar el RUC para emitir Factura")
        if not (doc.isdigit() and len(doc) == 11):
            raise HTTPException(status_code=400, detail="El RUC debe tener 11 dígitos")
    else:
        if not doc:
            raise HTTPException(status_code=400, detail="Debe indicar el DNI para emitir Boleta")
        if not (doc.isdigit() and len(doc) == 8):
            raise HTTPException(status_code=400, detail="El DNI debe tener 8 dígitos")

    # Calculate total and check stock
    total = 0.0
    for det in venta.detalles:
        prod = db.query(models.Producto).filter(models.Producto.id == det.producto_id).first()
        if not prod or prod.stock < det.cantidad:
            db.rollback()
            raise HTTPException(status_code=400, detail=f"Stock insuficiente para el producto ID {det.producto_id}")
        prod.stock -= det.cantidad
        total += det.cantidad * det.precio_unitario

    # Generar código de recojo único
    codigo_recojo = _generar_codigo_recojo(db)

    db_venta = models.Venta(
        cliente_id=venta.cliente_id,
        metodo_pago=venta.metodo_pago,
        tipo_comprobante=venta.tipo_comprobante,
        documento_fiscal=doc,
        total=total,
        codigo_recojo=codigo_recojo,
        estado=models.VentaEstado.PENDIENTE,
    )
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

def _generar_codigo_recojo(db):
    import secrets, string
    for _ in range(50):
        codigo = "SRB-" + "".join(secrets.choice(string.ascii_uppercase + string.digits) for _ in range(6))
        if not db.query(models.Venta).filter(models.Venta.codigo_recojo == codigo).first():
            return codigo
    return f"SRB-{db.query(models.Venta).count() + 1:06d}"

@app.get("/api/ventas", response_model=List[schemas.Venta])
def read_ventas(skip: int = 0, limit: int = 100, db: Session = Depends(get_db), current_user: models.Usuario = Depends(auth.require_roles(["Administrador", "Veterinario", "Recepcionista"]))):
    return db.query(models.Venta).order_by(models.Venta.fecha.desc()).offset(skip).limit(limit).all()

@app.get("/api/ventas/mias", response_model=List[schemas.Venta])
def read_mis_ventas(db: Session = Depends(get_db), current_user: models.Usuario = Depends(auth.require_roles(["Cliente"]))):
    cliente = db.query(models.Cliente).filter(models.Cliente.usuario_id == current_user.id).first()
    if not cliente:
        raise HTTPException(status_code=404, detail="No existe un perfil de cliente asociado a este usuario")
    return db.query(models.Venta).filter(models.Venta.cliente_id == cliente.id).order_by(models.Venta.fecha.desc()).all()

@app.put("/api/ventas/{venta_id}/estado", response_model=schemas.Venta)
def update_venta_estado(venta_id: int, estado: str, db: Session = Depends(get_db), current_user: models.Usuario = Depends(auth.require_roles(["Administrador", "Recepcionista"]))):
    db_venta = db.query(models.Venta).filter(models.Venta.id == venta_id).first()
    if not db_venta:
        raise HTTPException(status_code=404, detail="Venta no encontrada")
    try:
        nuevo_estado = getattr(models.VentaEstado, estado.upper())
    except AttributeError:
        raise HTTPException(status_code=400, detail="Estado inválido")
    db_venta.estado = nuevo_estado
    db.commit()
    db.refresh(db_venta)
    return db_venta

# --- Vacunas y Recordatorios ---
@app.post("/api/mascotas/{mascota_id}/vacunas", response_model=schemas.Vacuna)
def create_vacuna(mascota_id: int, vacuna: schemas.VacunaCreate, db: Session = Depends(get_db), current_user: models.Usuario = Depends(auth.require_roles(["Administrador", "Veterinario"]))):
    mascota = db.query(models.Mascota).filter(models.Mascota.id == mascota_id).first()
    if not mascota:
        raise HTTPException(status_code=404, detail="Mascota no encontrada")

    tipo = (vacuna.tipo or "").strip()
    producto = None
    if vacuna.producto_id:
        producto = db.query(models.Producto).filter(models.Producto.id == vacuna.producto_id).first()
        if not producto:
            raise HTTPException(status_code=404, detail="Producto no encontrado")
        if producto.stock <= 0:
            raise HTTPException(status_code=400, detail=f"Stock insuficiente para '{producto.nombre}'")
        if not tipo:
            tipo = producto.nombre

    if not tipo:
        raise HTTPException(status_code=400, detail="Debes indicar el tipo de vacuna o elegir un producto del inventario")

    proxima_dosis = vacuna.proxima_dosis
    if vacuna.intervalo_dias and vacuna.intervalo_dias > 0:
        proxima_dosis = vacuna.fecha_aplicacion + timedelta(days=vacuna.intervalo_dias)

    db_vacuna = models.Vacuna(
        tipo=tipo,
        fecha_aplicacion=vacuna.fecha_aplicacion,
        proxima_dosis=proxima_dosis,
        producto_id=vacuna.producto_id,
        intervalo_dias=vacuna.intervalo_dias,
        mascota_id=mascota_id,
        veterinario_id=current_user.id,
    )
    if producto:
        producto.stock -= 1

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
            "mascota_id": v.mascota_id,
            "tipo": v.tipo,
            "proxima_dosis": v.proxima_dosis,
            "mascota_nombre": v.mascota.nombre,
            "cliente_nombre": v.mascota.propietario.nombre,
            "cliente_telefono": v.mascota.propietario.telefono
        })
    resultados.sort(key=lambda x: x["proxima_dosis"])
    return resultados

# --- Reportes y Gráficos (Phase 6) ---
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

# --- Gestión de Usuarios (RF-014) ---
@app.get("/api/usuarios", response_model=List[schemas.Usuario])
def read_usuarios(db: Session = Depends(get_db), current_user: models.Usuario = Depends(auth.require_roles(["Administrador"]))):
    return db.query(models.Usuario).order_by(models.Usuario.id).all()

@app.post("/api/usuarios", response_model=schemas.Usuario)
def create_usuario(usuario: schemas.UsuarioCreate, db: Session = Depends(get_db), current_user: models.Usuario = Depends(auth.require_roles(["Administrador"]))):
    try:
        rol_valido = models.RolEnum(usuario.rol)
    except ValueError:
        raise HTTPException(status_code=400, detail="Rol inválido")
    if db.query(models.Usuario).filter(models.Usuario.username == usuario.username).first():
        raise HTTPException(status_code=400, detail="El nombre de usuario ya existe")
    db_usuario = models.Usuario(
        username=usuario.username,
        hashed_password=auth.get_password_hash(usuario.password),
        rol=rol_valido,
        is_active=True,
    )
    db.add(db_usuario)
    db.commit()
    db.refresh(db_usuario)
    return db_usuario

@app.put("/api/usuarios/{usuario_id}", response_model=schemas.Usuario)
def update_usuario(usuario_id: int, usuario: schemas.UsuarioUpdate, db: Session = Depends(get_db), current_user: models.Usuario = Depends(auth.require_roles(["Administrador"]))):
    db_usuario = db.query(models.Usuario).filter(models.Usuario.id == usuario_id).first()
    if not db_usuario:
        raise HTTPException(status_code=404, detail="Usuario no encontrado")
    if usuario.username and usuario.username != db_usuario.username:
        if db.query(models.Usuario).filter(models.Usuario.username == usuario.username).first():
            raise HTTPException(status_code=400, detail="El nombre de usuario ya existe")
        db_usuario.username = usuario.username
    if usuario.rol is not None:
        try:
            db_usuario.rol = models.RolEnum(usuario.rol)
        except ValueError:
            raise HTTPException(status_code=400, detail="Rol inválido")
    if usuario.password:
        db_usuario.hashed_password = auth.get_password_hash(usuario.password)
    if usuario.is_active is not None:
        if usuario_id == current_user.id and not usuario.is_active:
            raise HTTPException(status_code=400, detail="No puedes desactivar tu propia cuenta")
        db_usuario.is_active = usuario.is_active
    db.commit()
    db.refresh(db_usuario)
    return db_usuario

@app.delete("/api/usuarios/{usuario_id}")
def delete_usuario(usuario_id: int, db: Session = Depends(get_db), current_user: models.Usuario = Depends(auth.require_roles(["Administrador"]))):
    if usuario_id == current_user.id:
        raise HTTPException(status_code=400, detail="No puedes eliminar tu propia cuenta")
    db_usuario = db.query(models.Usuario).filter(models.Usuario.id == usuario_id).first()
    if not db_usuario:
        raise HTTPException(status_code=404, detail="Usuario no encontrado")
    db.delete(db_usuario)
    db.commit()
    return {"detail": "Usuario eliminado"}
