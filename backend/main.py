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
import secrets
import hashlib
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
            if "nombre" in cols and "razon_social" not in cols:
                conn.execute(text("ALTER TABLE proveedores RENAME COLUMN nombre TO razon_social"))
            if "razon_social" not in cols:
                conn.execute(text("ALTER TABLE proveedores ADD COLUMN razon_social VARCHAR"))
            if "contacto" not in cols:
                conn.execute(text("ALTER TABLE proveedores ADD COLUMN contacto VARCHAR"))
            if "moneda" not in cols:
                conn.execute(text("ALTER TABLE proveedores ADD COLUMN moneda VARCHAR"))
                conn.execute(text("UPDATE proveedores SET moneda = 'SOL' WHERE moneda IS NULL"))
            if "direccion" not in cols:
                conn.execute(text("ALTER TABLE proveedores ADD COLUMN direccion VARCHAR"))
            if "email" not in cols:
                conn.execute(text("ALTER TABLE proveedores ADD COLUMN email VARCHAR"))
    if "productos" in inspector.get_table_names():
        cols = {c["name"] for c in inspector.get_columns("productos")}
        with engine.begin() as conn:
            if "codigo" in cols and "sku" not in cols:
                conn.execute(text("ALTER TABLE productos RENAME COLUMN codigo TO sku"))
            if "codigo_barra" not in cols:
                conn.execute(text("ALTER TABLE productos ADD COLUMN codigo_barra VARCHAR"))
            if "imagen" not in cols:
                conn.execute(text("ALTER TABLE productos ADD COLUMN imagen TEXT"))
            if "fecha_vencimiento" not in cols:
                conn.execute(text("ALTER TABLE productos ADD COLUMN fecha_vencimiento DATE"))
            if "es_perecible" not in cols:
                conn.execute(text("ALTER TABLE productos ADD COLUMN es_perecible BOOLEAN"))
                conn.execute(text("UPDATE productos SET es_perecible = 0 WHERE es_perecible IS NULL"))
            conn.execute(text("UPDATE productos SET es_perecible = 0 WHERE es_perecible IS NULL"))
            if "precio_compra" not in cols:
                conn.execute(text("ALTER TABLE productos ADD COLUMN precio_compra FLOAT"))
                conn.execute(text("UPDATE productos SET precio_compra = precio WHERE precio_compra IS NULL"))
            if "estado_almacen" not in cols:
                conn.execute(text("ALTER TABLE productos ADD COLUMN estado_almacen VARCHAR"))
                conn.execute(text("UPDATE productos SET estado_almacen = 'DISPONIBLE' WHERE estado_almacen IS NULL"))
            conn.execute(text("UPDATE productos SET estado_almacen = 'DISPONIBLE' WHERE estado_almacen = 'Disponible'"))
            conn.execute(text("UPDATE productos SET estado_almacen = 'NO_DISPONIBLE' WHERE estado_almacen = 'No disponible'"))
            conn.execute(text("UPDATE productos SET estado_almacen = 'DANIADO' WHERE estado_almacen = 'Dañado'"))
            conn.execute(text("UPDATE productos SET estado_almacen = 'VENCIDO' WHERE estado_almacen = 'Vencido'"))
            if "categoria_id" not in cols:
                conn.execute(text("ALTER TABLE productos ADD COLUMN categoria_id INTEGER"))
            if "familia_id" not in cols:
                conn.execute(text("ALTER TABLE productos ADD COLUMN familia_id INTEGER"))
            if "marca_id" not in cols:
                conn.execute(text("ALTER TABLE productos ADD COLUMN marca_id INTEGER"))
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
            if "serie" not in cols:
                conn.execute(text("ALTER TABLE ventas ADD COLUMN serie VARCHAR"))
            if "numero" not in cols:
                conn.execute(text("ALTER TABLE ventas ADD COLUMN numero VARCHAR"))
            if "nota_credito_id" not in cols:
                conn.execute(text("ALTER TABLE ventas ADD COLUMN nota_credito_id INTEGER"))
            if "monto_nota" not in cols:
                conn.execute(text("ALTER TABLE ventas ADD COLUMN monto_nota FLOAT"))
            conn.execute(text("UPDATE ventas SET tipo_comprobante = 'Boleta' WHERE tipo_comprobante IS NULL"))
            conn.execute(text("UPDATE ventas SET estado = 'PENDIENTE' WHERE estado IS NULL"))
            conn.execute(text("UPDATE ventas SET codigo_recojo = 'SRB-' || UPPER(HEX(RANDOMBLOB(3))) WHERE codigo_recojo IS NULL"))
            conn.execute(text("UPDATE ventas SET serie = CASE WHEN tipo_comprobante = 'Factura' THEN 'FA64' ELSE 'BA64' END WHERE serie IS NULL"))
            conn.execute(text("UPDATE ventas SET numero = printf('%010d', id) WHERE numero IS NULL"))
    if "ingresos" in inspector.get_table_names():
        cols = {c["name"] for c in inspector.get_columns("ingresos")}
        with engine.begin() as conn:
            if "tipo_comprobante" not in cols:
                conn.execute(text("ALTER TABLE ingresos ADD COLUMN tipo_comprobante VARCHAR"))
            if "serie" not in cols:
                conn.execute(text("ALTER TABLE ingresos ADD COLUMN serie VARCHAR"))
            if "numero" not in cols:
                conn.execute(text("ALTER TABLE ingresos ADD COLUMN numero VARCHAR"))
            conn.execute(text("UPDATE ingresos SET tipo_comprobante = 'Factura' WHERE tipo_comprobante IS NULL"))
    if "ingresos_detalle" in inspector.get_table_names():
        cols = {c["name"] for c in inspector.get_columns("ingresos_detalle")}
        with engine.begin() as conn:
            if "precio_venta" not in cols:
                conn.execute(text("ALTER TABLE ingresos_detalle ADD COLUMN precio_venta FLOAT"))
            if "fecha_vencimiento" not in cols:
                conn.execute(text("ALTER TABLE ingresos_detalle ADD COLUMN fecha_vencimiento DATE"))
    if "clientes" in inspector.get_table_names():
        cols = {c["name"] for c in inspector.get_columns("clientes")}
        with engine.begin() as conn:
            if "foto_url" not in cols:
                conn.execute(text("ALTER TABLE clientes ADD COLUMN foto_url TEXT"))
    if "citas" in inspector.get_table_names():
        cols = {c["name"] for c in inspector.get_columns("citas")}
        with engine.begin() as conn:
            if "veterinario_id" not in cols:
                conn.execute(text("ALTER TABLE citas ADD COLUMN veterinario_id INTEGER"))
            if "tipo" not in cols:
                conn.execute(text("ALTER TABLE citas ADD COLUMN tipo VARCHAR"))
            if "examen_auxiliar_id" not in cols:
                conn.execute(text("ALTER TABLE citas ADD COLUMN examen_auxiliar_id INTEGER"))
    if "pagos" in inspector.get_table_names():
        cols = {c["name"] for c in inspector.get_columns("pagos")}
        with engine.begin() as conn:
            if "tipo_comprobante" not in cols:
                conn.execute(text("ALTER TABLE pagos ADD COLUMN tipo_comprobante VARCHAR"))
            if "documento_fiscal" not in cols:
                conn.execute(text("ALTER TABLE pagos ADD COLUMN documento_fiscal VARCHAR"))
            if "serie" not in cols:
                conn.execute(text("ALTER TABLE pagos ADD COLUMN serie VARCHAR"))
            if "numero" not in cols:
                conn.execute(text("ALTER TABLE pagos ADD COLUMN numero VARCHAR"))
            conn.execute(text("UPDATE pagos SET tipo_comprobante = 'Boleta' WHERE tipo_comprobante IS NULL"))
    if "ventas" in inspector.get_table_names():
        cols = {c["name"] for c in inspector.get_columns("ventas")}
        with engine.begin() as conn:
            if "usuario_id" not in cols:
                conn.execute(text("ALTER TABLE ventas ADD COLUMN usuario_id INTEGER"))
    if "usuarios" in inspector.get_table_names():
        cols = {c["name"] for c in inspector.get_columns("usuarios")}
        with engine.begin() as conn:
            if "email" not in cols:
                conn.execute(text("ALTER TABLE usuarios ADD COLUMN email VARCHAR"))

_migrate_schema()

def _migrar_skus():
    from sqlalchemy import text
    try:
        with SessionLocal() as db:
            productos = db.query(models.Producto).order_by(models.Producto.id).all()
            if not productos:
                return
            numericos = [p.sku for p in productos if p.sku and p.sku.isdigit()]
            if len(numericos) == len(productos):
                return
            nxt = max([int(s) for s in numericos] + [20260000]) + 1
            for p in productos:
                if not p.sku or not p.sku.isdigit():
                    p.sku = str(nxt)
                    nxt += 1
            db.commit()
    except Exception:
        pass

_migrar_skus()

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
    # Se acepta como identificador el username o el correo electrónico.
    user = db.query(models.Usuario).filter(models.Usuario.username == form_data.username).first()
    if not user:
        user = _buscar_usuario_por_email(db, form_data.username)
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
            "estado": cita.estado.value,
            "veterinario": cita.veterinario_nombre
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

    if cita.tipo == "Examen auxiliar":
        examen = db.query(models.ExamenAuxiliar).filter(models.ExamenAuxiliar.id == cita.examen_auxiliar_id).first()
        if not examen or examen.activo is False:
            raise HTTPException(status_code=400, detail="Debe seleccionar un examen auxiliar válido para este tipo de cita")

    cfg = get_horarios(db)
    duracion = cfg["duracion_min"]
    conflict_query = db.query(models.Cita).filter(
        models.Cita.fecha_hora >= cita.fecha_hora - timedelta(minutes=duracion - 1),
        models.Cita.fecha_hora < cita.fecha_hora + timedelta(minutes=duracion),
        models.Cita.estado != models.EstadoCita.CANCELADA
    )
    if cita.veterinario_id:
        conflict_query = conflict_query.filter(models.Cita.veterinario_id == cita.veterinario_id)
    conflict = conflict_query.first()
    if conflict:
        raise HTTPException(status_code=409, detail="Ese horario ya está ocupado para el veterinario seleccionado. Elige otra hora.")

    # Todas las citas creadas por clientes quedan en PENDIENTE (pago obligatorio)
    if current_user.rol == models.RolEnum.CLIENTE:
        estado_inicial = models.EstadoCita.PENDIENTE
    else:
        estado_inicial = models.EstadoCita.PROGRAMADA

    db_cita = models.Cita(**cita.model_dump(), estado=estado_inicial)
    db.add(db_cita)
    db.flush()

    if cita.tipo == "Examen auxiliar" and cita.examen_auxiliar_id:
        db.add(models.OrdenExamen(
            cita_id=db_cita.id,
            examen_auxiliar_id=cita.examen_auxiliar_id,
            estado="PENDIENTE",
            observaciones=cita.motivo,
        ))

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
    conflict_query = db.query(models.Cita).filter(
        models.Cita.id != cita_id,
        models.Cita.fecha_hora >= payload.fecha_hora - timedelta(minutes=duracion - 1),
        models.Cita.fecha_hora < payload.fecha_hora + timedelta(minutes=duracion),
        models.Cita.estado != models.EstadoCita.CANCELADA
    )
    if db_cita.veterinario_id:
        conflict_query = conflict_query.filter(models.Cita.veterinario_id == db_cita.veterinario_id)
    conflict = conflict_query.first()
    if conflict:
        raise HTTPException(status_code=409, detail="Ese horario ya está ocupado para el veterinario seleccionado. Elige otra hora.")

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
            "tipo": c.tipo or "Consulta médica",
            "examen_auxiliar_id": c.examen_auxiliar_id,
            "examen_auxiliar_nombre": c.examen_auxiliar_nombre,
            "estado": c.estado.value if hasattr(c.estado, "value") else c.estado,
            "motivo_cancelacion": c.motivo_cancelacion,
            "mascota_id": c.mascota_id,
            "mascota_nombre": c.mascota.nombre,
            "veterinario_id": c.veterinario_id,
            "veterinario_nombre": c.veterinario_nombre,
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
CLAVE_PAGO_CONFIG = "pago_config"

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


def get_pago_config(db: Session) -> dict:
    row = db.query(models.Configuracion).filter(models.Configuracion.clave == CLAVE_PAGO_CONFIG).first()
    defaults = {
        "pago_requerido": True,
        "costo_cita": 30.0,
        "metodos": ["YAPE", "PLIN", "TARJETA", "EFECTIVO"],
        "tipos": {"Consulta médica": 30.0, "Control / Seguimiento": 25.0, "Vacunación": 35.0, "Baño / Aseo": 20.0, "Examen auxiliar": 0.0, "Cirugía": 100.0}
    }
    if not row or not row.valor:
        return defaults
    try:
        data = json.loads(row.valor)
        merged = dict(defaults)
        merged.update(data)
        # Asegurar que metodos y tipos existan
        if "metodos" not in merged:
            merged["metodos"] = defaults["metodos"]
        if "tipos" not in merged:
            merged["tipos"] = defaults["tipos"]
        return merged
    except Exception:
        return defaults


def save_pago_config(db: Session, config: dict):
    row = db.query(models.Configuracion).filter(models.Configuracion.clave == CLAVE_PAGO_CONFIG).first()
    if row:
        row.valor = json.dumps(config)
    else:
        db.add(models.Configuracion(clave=CLAVE_PAGO_CONFIG, valor=json.dumps(config)))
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


@app.get("/api/configuracion/pago")
def read_config_pago(db: Session = Depends(get_db), current_user: models.Usuario = Depends(auth.require_roles(["Administrador", "Veterinario", "Recepcionista", "Cliente"]))):
    return get_pago_config(db)


@app.put("/api/configuracion/pago")
def update_config_pago(payload: dict, db: Session = Depends(get_db), current_user: models.Usuario = Depends(auth.require_roles(["Administrador"]))):
    # payload expected to be a JSON with keys like pago_requerido, costo_cita, metodos, tipos
    save_pago_config(db, payload)
    return get_pago_config(db)


@app.post("/api/citas/{cita_id}/pagos", response_model=schemas.Pago)
def create_pago_cita(cita_id: int, pago: schemas.PagoCreate, db: Session = Depends(get_db), current_user: models.Usuario = Depends(auth.require_roles(["Administrador", "Cliente"]))):
    db_cita = db.query(models.Cita).filter(models.Cita.id == cita_id).first()
    if not db_cita:
        raise HTTPException(status_code=404, detail="Cita no encontrada")
    # ownership check for clientes
    if current_user.rol == models.RolEnum.CLIENTE:
        cliente = db.query(models.Cliente).filter(models.Cliente.usuario_id == current_user.id).first()
        if not cliente or db_cita.mascota.cliente_id != cliente.id:
            raise HTTPException(status_code=403, detail="No tienes permiso para pagar esta cita")

    cfg = get_pago_config(db)
    # determine amount
    monto = pago.monto
    if monto is None:
        if db_cita.tipo == "Examen auxiliar" and db_cita.examen_auxiliar_id:
            examen = db.query(models.ExamenAuxiliar).filter(models.ExamenAuxiliar.id == db_cita.examen_auxiliar_id).first()
            monto = examen.precio if examen else cfg.get("costo_cita", 0.0)
        else:
            tipos = cfg.get("tipos", {})
            monto = tipos.get(db_cita.tipo, cfg.get("costo_cita", 0.0))

    metodo = pago.metodo.upper() if pago.metodo else "YAPE"
    if metodo not in [m.upper() for m in cfg.get("metodos", [])]:
        raise HTTPException(status_code=400, detail=f"Método de pago no soportado: {pago.metodo}")

    # Guardar tipo_comprobante y documento_fiscal si vienen en el request
    tipo_comprobante = pago.tipo_comprobante or "Boleta"
    documento_fiscal = pago.documento_fiscal

    referencia = secrets.token_hex(8)
    db_pago = models.Pago(
        cita_id=cita_id, 
        monto=monto, 
        metodo=metodo, 
        estado="PENDIENTE", 
        referencia=referencia,
        tipo_comprobante=tipo_comprobante,
        documento_fiscal=documento_fiscal
    )
    db.add(db_pago)
    db.commit()
    db.refresh(db_pago)
    return db_pago


@app.post("/api/pagos/{pago_id}/procesar", response_model=schemas.Pago)
def procesar_pago(pago_id: int, resultado: dict = None, db: Session = Depends(get_db), current_user: models.Usuario = Depends(auth.require_roles(["Administrador", "Cliente"]))):
    db_pago = db.query(models.Pago).filter(models.Pago.id == pago_id).first()
    if not db_pago:
        raise HTTPException(status_code=404, detail="Pago no encontrado")
    # allow client only for their cita
    if current_user.rol == models.RolEnum.CLIENTE:
        cliente = db.query(models.Cliente).filter(models.Cliente.usuario_id == current_user.id).first()
        if not cliente or not db_pago.cita or db_pago.cita.mascota.cliente_id != cliente.id:
            raise HTTPException(status_code=403, detail="No tienes permiso para procesar este pago")

    # resultado should be a dict like {"success": true}
    success = False
    if resultado and isinstance(resultado, dict):
        success = bool(resultado.get("success"))
    # default to success simulation
    if resultado is None:
        success = True

    if success:
        db_pago.estado = "COMPLETADO"
        db_pago.detalle = "Pago simulado completado"
        # Generar comprobante (boleta/factura) como en ventas
        if db_pago.cita:
            try:
                if db_pago.cita.estado == models.EstadoCita.PENDIENTE:
                    db_pago.cita.estado = models.EstadoCita.PROGRAMADA
            except Exception:
                pass
        
        # Obtener cliente para documento fiscal
        cliente = None
        if db_pago.cita:
            cliente = db_pago.cita.mascota.propietario
        
        # Determinar tipo de comprobante y documento (default boleta con DNI del cliente)
        tipo_comprobante = db_pago.tipo_comprobante or "Boleta"
        documento_fiscal = db_pago.documento_fiscal
        if not documento_fiscal and cliente:
            documento_fiscal = cliente.dni
        
        # Validar documento según tipo comprobante
        if tipo_comprobante == "Factura":
            if not documento_fiscal or not (documento_fiscal.isdigit() and len(documento_fiscal) == 11):
                documento_fiscal = cliente.dni if cliente else "00000000"
                tipo_comprobante = "Boleta"
        else:
            if not documento_fiscal:
                documento_fiscal = cliente.dni if cliente else "00000000"
        
        # Generar serie y número (BA64 para boleta, FA64 para factura)
        serie = "FA64" if tipo_comprobante == "Factura" else "BA64"
        fila = db.query(models.ComprobanteSeq).filter(models.ComprobanteSeq.serie == serie).first()
        if not fila:
            ultimo = 0
            for v in db.query(models.Venta.serie, models.Venta.numero).filter(models.Venta.serie == serie).all():
                if v.numero and v.numero.isdigit():
                    ultimo = max(ultimo, int(v.numero))
            # También revisar pagos existentes
            for p in db.query(models.Pago.serie, models.Pago.numero).filter(models.Pago.serie == serie).all():
                if p.numero and p.numero.isdigit():
                    ultimo = max(ultimo, int(p.numero))
            fila = models.ComprobanteSeq(serie=serie, ultimo_numero=ultimo)
            db.add(fila)
            db.flush()
        fila.ultimo_numero += 1
        numero = f"{fila.ultimo_numero:010d}"
        
        db_pago.tipo_comprobante = tipo_comprobante
        db_pago.documento_fiscal = documento_fiscal
        db_pago.serie = serie
        db_pago.numero = numero
    else:
        db_pago.estado = "FALLIDO"
        db_pago.detalle = "Pago simulado fallido"

    db.commit()
    db.refresh(db_pago)
    return db_pago


@app.get("/api/pagos/mios", response_model=List[schemas.Pago])
def read_mis_pagos(db: Session = Depends(get_db), current_user: models.Usuario = Depends(auth.require_roles(["Cliente"]))):
    cliente = db.query(models.Cliente).filter(models.Cliente.usuario_id == current_user.id).first()
    if not cliente:
        raise HTTPException(status_code=404, detail="No existe un perfil de cliente asociado a este usuario")
    cita_ids = [c.id for c in db.query(models.Cita.id).join(models.Mascota).filter(models.Mascota.cliente_id == cliente.id).all()]
    if not cita_ids:
        return []
    pagos = db.query(models.Pago).filter(models.Pago.cita_id.in_(cita_ids)).order_by(models.Pago.fecha.desc()).all()
    return pagos

@app.get("/api/citas/disponibilidad", response_model=schemas.DisponibilidadDia)
def get_disponibilidad_dia(fecha: date, veterinario_id: Optional[int] = None, db: Session = Depends(get_db), current_user: models.Usuario = Depends(auth.require_roles(["Administrador", "Veterinario", "Recepcionista", "Cliente"]))):
    cfg = get_horarios(db)
    iso_dia = fecha.isoweekday()

    if iso_dia not in cfg["dias"]:
        return {"fecha": fecha, "dia": iso_dia, "disponible": False, "horarios": []}

    citas_query = db.query(models.Cita).filter(
        func.date(models.Cita.fecha_hora) == fecha,
        models.Cita.estado != models.EstadoCita.CANCELADA
    )
    if veterinario_id:
        citas_query = citas_query.filter(models.Cita.veterinario_id == veterinario_id)
    citas_dia = citas_query.all()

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
    consulta_ids = [c.id for c in consultas]
    recetas = db.query(models.RecetaMedica).filter(models.RecetaMedica.consulta_id.in_(consulta_ids)).order_by(models.RecetaMedica.fecha.desc()).all() if consulta_ids else []
    examenes = db.query(models.OrdenExamen).join(models.Consulta, models.OrdenExamen.consulta_id == models.Consulta.id).filter(models.Consulta.mascota_id == mascota_id).order_by(models.OrdenExamen.fecha.desc()).all()
    referencias = db.query(models.ReferenciaMedica).filter(models.ReferenciaMedica.consulta_id.in_(consulta_ids)).order_by(models.ReferenciaMedica.fecha.desc()).all() if consulta_ids else []
    return {"vacunas": vacunas, "consultas": consultas, "recetas": recetas, "examenes": examenes, "referencias": referencias}

def _crear_ordenes_consulta(db, db_consulta, consulta, usuario):
    """Crea recetas, órdenes de examen y referencia asociadas a una consulta."""
    for rec in consulta.recetas or []:
        if rec.nombre_medicamento and rec.nombre_medicamento.strip():
            db.add(models.RecetaMedica(
                consulta_id=db_consulta.id,
                producto_id=rec.producto_id or None,
                nombre_medicamento=rec.nombre_medicamento.strip(),
                dosis=rec.dosis,
                cantidad=rec.cantidad,
                indicaciones=rec.indicaciones,
            ))
    for ex in consulta.examenes or []:
        examen = db.query(models.ExamenAuxiliar).filter(models.ExamenAuxiliar.id == ex.examen_auxiliar_id).first()
        if not examen or examen.activo is False:
            raise HTTPException(status_code=400, detail=f"Examen auxiliar inválido (id {ex.examen_auxiliar_id})")
        db.add(models.OrdenExamen(
            consulta_id=db_consulta.id,
            examen_auxiliar_id=ex.examen_auxiliar_id,
            resultado=ex.resultado,
            observaciones=ex.observaciones,
            estado="REALIZADO" if (ex.resultado or "").strip() else "PENDIENTE",
        ))
    if consulta.referencia and consulta.referencia.centro_destino.strip():
        db.add(models.ReferenciaMedica(
            consulta_id=db_consulta.id,
            centro_destino=consulta.referencia.centro_destino.strip(),
            especialidad=consulta.referencia.especialidad,
            motivo=consulta.referencia.motivo,
        ))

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
    db.flush()
    _crear_ordenes_consulta(db, db_consulta, consulta, current_user)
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
    db.flush()
    _crear_ordenes_consulta(db, db_consulta, consulta, current_user)

    if db_cita.orden_examen and db_cita.orden_examen.estado == "PENDIENTE":
        db_cita.orden_examen.estado = "REALIZADO"

    db.commit()
    db.refresh(db_consulta)
    return db_consulta

# --- Exámenes Auxiliares (catálogo) ---

@app.get("/api/examenes-auxiliares", response_model=List[schemas.ExamenAuxiliar])
def read_examenes_auxiliares(db: Session = Depends(get_db), current_user: models.Usuario = Depends(auth.require_roles(["Administrador", "Veterinario", "Recepcionista", "Cliente"]))):
    return db.query(models.ExamenAuxiliar).order_by(models.ExamenAuxiliar.nombre.asc()).all()

@app.post("/api/examenes-auxiliares", response_model=schemas.ExamenAuxiliar)
def create_examen_auxiliar(examen: schemas.ExamenAuxiliarCreate, db: Session = Depends(get_db), current_user: models.Usuario = Depends(auth.require_roles(["Administrador"]))):
    nombre = examen.nombre.strip()
    if not nombre:
        raise HTTPException(status_code=400, detail="El nombre del examen es obligatorio")
    existe = db.query(models.ExamenAuxiliar).filter(models.ExamenAuxiliar.nombre == nombre).first()
    if existe:
        raise HTTPException(status_code=400, detail="Ya existe un examen con ese nombre")
    datos = examen.model_dump()
    datos["nombre"] = nombre
    db_examen = models.ExamenAuxiliar(**datos)
    db.add(db_examen)
    db.commit()
    db.refresh(db_examen)
    return db_examen

@app.put("/api/examenes-auxiliares/{examen_id}", response_model=schemas.ExamenAuxiliar)
def update_examen_auxiliar(examen_id: int, payload: schemas.ExamenAuxiliarCreate, db: Session = Depends(get_db), current_user: models.Usuario = Depends(auth.require_roles(["Administrador"]))):
    db_examen = db.query(models.ExamenAuxiliar).filter(models.ExamenAuxiliar.id == examen_id).first()
    if not db_examen:
        raise HTTPException(status_code=404, detail="Examen no encontrado")
    nombre = payload.nombre.strip()
    if not nombre:
        raise HTTPException(status_code=400, detail="El nombre del examen es obligatorio")
    existe = db.query(models.ExamenAuxiliar).filter(models.ExamenAuxiliar.nombre == nombre, models.ExamenAuxiliar.id != examen_id).first()
    if existe:
        raise HTTPException(status_code=400, detail="Ya existe un examen con ese nombre")
    for campo, valor in payload.model_dump().items():
        setattr(db_examen, campo, valor)
    db_examen.nombre = nombre
    db.commit()
    db.refresh(db_examen)
    return db_examen

@app.delete("/api/examenes-auxiliares/{examen_id}")
def delete_examen_auxiliar(examen_id: int, db: Session = Depends(get_db), current_user: models.Usuario = Depends(auth.require_roles(["Administrador"]))):
    db_examen = db.query(models.ExamenAuxiliar).filter(models.ExamenAuxiliar.id == examen_id).first()
    if not db_examen:
        raise HTTPException(status_code=404, detail="Examen no encontrado")
    usado = db.query(models.OrdenExamen).filter(models.OrdenExamen.examen_auxiliar_id == examen_id).first()
    if usado:
        db_examen.activo = False
        db.commit()
        return {"detail": "Examen desactivado (ya tiene órdenes registradas)"}
    db.delete(db_examen)
    db.commit()
    return {"detail": "Examen eliminado"}

# --- Órdenes Médicas: recetas, exámenes y referencias ---

def _verificar_mascota_cliente(db, mascota_id, current_user):
    db_mascota = db.query(models.Mascota).filter(models.Mascota.id == mascota_id).first()
    if not db_mascota:
        raise HTTPException(status_code=404, detail="Mascota no encontrada")
    if current_user.rol == models.RolEnum.CLIENTE:
        cliente = db.query(models.Cliente).filter(models.Cliente.usuario_id == current_user.id).first()
        if not cliente or db_mascota.cliente_id != cliente.id:
            raise HTTPException(status_code=403, detail="No tienes permiso para ver esta mascota")
    return db_mascota

@app.get("/api/mascotas/{mascota_id}/recetas", response_model=List[schemas.RecetaMedica])
def read_recetas_mascota(mascota_id: int, db: Session = Depends(get_db), current_user: models.Usuario = Depends(auth.require_roles(["Administrador", "Veterinario", "Recepcionista", "Cliente"]))):
    _verificar_mascota_cliente(db, mascota_id, current_user)
    consulta_ids = [c.id for c in db.query(models.Consulta.id).filter(models.Consulta.mascota_id == mascota_id).all()]
    if not consulta_ids:
        return []
    return db.query(models.RecetaMedica).filter(models.RecetaMedica.consulta_id.in_(consulta_ids)).order_by(models.RecetaMedica.fecha.desc()).all()

@app.get("/api/mascotas/{mascota_id}/examenes", response_model=List[schemas.OrdenExamen])
def read_examenes_mascota(mascota_id: int, db: Session = Depends(get_db), current_user: models.Usuario = Depends(auth.require_roles(["Administrador", "Veterinario", "Recepcionista", "Cliente"]))):
    _verificar_mascota_cliente(db, mascota_id, current_user)
    return db.query(models.OrdenExamen).join(models.Consulta, models.OrdenExamen.consulta_id == models.Consulta.id).filter(models.Consulta.mascota_id == mascota_id).order_by(models.OrdenExamen.fecha.desc()).all()

@app.get("/api/mascotas/{mascota_id}/referencias", response_model=List[schemas.ReferenciaMedica])
def read_referencias_mascota(mascota_id: int, db: Session = Depends(get_db), current_user: models.Usuario = Depends(auth.require_roles(["Administrador", "Veterinario", "Recepcionista", "Cliente"]))):
    _verificar_mascota_cliente(db, mascota_id, current_user)
    consulta_ids = [c.id for c in db.query(models.Consulta.id).filter(models.Consulta.mascota_id == mascota_id).all()]
    if not consulta_ids:
        return []
    return db.query(models.ReferenciaMedica).filter(models.ReferenciaMedica.consulta_id.in_(consulta_ids)).order_by(models.ReferenciaMedica.fecha.desc()).all()

@app.put("/api/examenes/{orden_id}/resultado", response_model=schemas.OrdenExamen)
def update_orden_examen_resultado(orden_id: int, payload: schemas.OrdenExamenUpdate, db: Session = Depends(get_db), current_user: models.Usuario = Depends(auth.require_roles(["Administrador", "Veterinario"]))):
    db_orden = db.query(models.OrdenExamen).filter(models.OrdenExamen.id == orden_id).first()
    if not db_orden:
        raise HTTPException(status_code=404, detail="Orden de examen no encontrada")
    if payload.resultado is not None:
        db_orden.resultado = payload.resultado
    if payload.observaciones is not None:
        db_orden.observaciones = payload.observaciones
    if payload.estado is not None:
        if payload.estado.upper() not in ["PENDIENTE", "REALIZADO", "ANULADA"]:
            raise HTTPException(status_code=400, detail="Estado inválido (PENDIENTE, REALIZADO o ANULADA)")
        db_orden.estado = payload.estado.upper()
    elif (db_orden.resultado or "").strip():
        db_orden.estado = "REALIZADO"
    db.commit()
    db.refresh(db_orden)
    return db_orden

@app.get("/api/ordenes-medicas/mias", response_model=schemas.OrdenesMedicasCliente)
def read_mis_ordenes_medicas(db: Session = Depends(get_db), current_user: models.Usuario = Depends(auth.require_roles(["Cliente"]))):
    cliente = db.query(models.Cliente).filter(models.Cliente.usuario_id == current_user.id).first()
    if not cliente:
        raise HTTPException(status_code=404, detail="No existe un perfil de cliente asociado a este usuario")
    mascota_ids = [m.id for m in db.query(models.Mascota.id).filter(models.Mascota.cliente_id == cliente.id).all()]
    if not mascota_ids:
        return {"recetas": [], "examenes": [], "referencias": []}
    consulta_ids = [c.id for c in db.query(models.Consulta.id).filter(models.Consulta.mascota_id.in_(mascota_ids)).all()]
    recetas = db.query(models.RecetaMedica).filter(models.RecetaMedica.consulta_id.in_(consulta_ids)).order_by(models.RecetaMedica.fecha.desc()).all() if consulta_ids else []
    referencias = db.query(models.ReferenciaMedica).filter(models.ReferenciaMedica.consulta_id.in_(consulta_ids)).order_by(models.ReferenciaMedica.fecha.desc()).all() if consulta_ids else []
    examenes_consulta = db.query(models.OrdenExamen).filter(models.OrdenExamen.consulta_id.in_(consulta_ids)).all() if consulta_ids else []
    examenes_cita = db.query(models.OrdenExamen).join(models.Cita, models.OrdenExamen.cita_id == models.Cita.id).filter(models.Cita.mascota_id.in_(mascota_ids)).all()
    vistos = set()
    examenes = []
    for e in examenes_consulta + examenes_cita:
        if e.id not in vistos:
            vistos.add(e.id)
            examenes.append(e)
    examenes.sort(key=lambda e: e.fecha, reverse=True)

    mascota_ids_orden = set(mascota_ids)
    mascota_por_consulta = {}
    if consulta_ids:
        consultas = db.query(models.Consulta.id, models.Consulta.mascota_id).filter(models.Consulta.id.in_(consulta_ids)).all()
        mascota_por_consulta = {c_id: m_id for c_id, m_id in consultas}
    nombres_mascota = {m.id: m.nombre for m in db.query(models.Mascota).filter(models.Mascota.id.in_(mascota_ids_orden)).all()}

    def _mascota_nombre(it):
        if getattr(it, "consulta_id", None):
            return nombres_mascota.get(mascota_por_consulta.get(it.consulta_id))
        cita = getattr(it, "cita", None)
        if cita is not None:
            return nombres_mascota.get(cita.mascota_id)
        return None

    for it in list(recetas) + list(referencias) + examenes:
        it.mascota_nombre = _mascota_nombre(it)
    return {"recetas": recetas, "examenes": examenes, "referencias": referencias}

# --- Inventario (Productos) CRUD ---

def _registrar_movimiento(db, producto, tipo, cantidad, estado_anterior=None, estado_nuevo=None, observacion=None, referencia=None, usuario=None):
    db.add(models.MovimientoStock(
        producto_id=producto.id,
        tipo_movimiento=tipo,
        cantidad=cantidad,
        estado_anterior=estado_anterior,
        estado_nuevo=estado_nuevo,
        observacion=observacion,
        referencia=referencia,
        usuario_id=usuario.id if usuario else None,
    ))

def _estado_almacen_member(valor):
    for e in models.EstadoAlmacen:
        if e.value == valor or e.name == valor:
            return e
    return None

def _asegurar_stock_almacen(db, producto):
    """Si el producto aún no tiene desglose por almacén, lo crea con todo su stock en su almacén actual."""
    existe = db.query(models.StockAlmacen).filter(models.StockAlmacen.producto_id == producto.id).first()
    if existe:
        return False
    almacen = producto.estado_almacen.value if producto.estado_almacen else "Disponible"
    db.add(models.StockAlmacen(producto_id=producto.id, almacen=almacen, cantidad=producto.stock or 0))
    db.flush()
    return True

def _get_stock_almacen(db, producto, almacen):
    _asegurar_stock_almacen(db, producto)
    row = db.query(models.StockAlmacen).filter(
        models.StockAlmacen.producto_id == producto.id,
        models.StockAlmacen.almacen == almacen,
    ).first()
    if row:
        return row
    row = models.StockAlmacen(producto_id=producto.id, almacen=almacen, cantidad=0)
    db.add(row)
    db.flush()
    return row

def _sumar_stock_almacen(db, producto, almacen, cantidad):
    row = _get_stock_almacen(db, producto, almacen)
    row.cantidad = (row.cantidad or 0) + cantidad
    return row

def _restar_stock_almacen(db, producto, almacen, cantidad):
    row = _get_stock_almacen(db, producto, almacen)
    if (row.cantidad or 0) < cantidad:
        raise HTTPException(status_code=400, detail=f"Stock insuficiente en almacén '{almacen}' (disponible: {row.cantidad or 0})")
    row.cantidad -= cantidad
    return row

def _backfill_stock_almacen():
    from sqlalchemy import inspect
    if "productos_stock_almacen" not in inspect(engine).get_table_names():
        models.Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        for prod in db.query(models.Producto).all():
            _asegurar_stock_almacen(db, prod)
        db.commit()

_backfill_stock_almacen()

SKU_INICIAL = 20260001

def _next_sku(db):
    skus = db.query(models.Producto.sku).all()
    numericos = [int(s[0]) for s in skus if s[0] and s[0].isdigit()]
    nxt = max(numericos + [SKU_INICIAL - 1]) + 1
    return str(nxt)

@app.get("/api/productos/next-sku", response_model=schemas.NextSkuResponse)
def read_next_sku(db: Session = Depends(get_db), current_user: models.Usuario = Depends(auth.require_roles(["Administrador", "Recepcionista"]))):
    return {"sku": _next_sku(db)}

@app.get("/api/productos", response_model=List[schemas.Producto])
def read_productos(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    return db.query(models.Producto).offset(skip).limit(limit).all()

@app.post("/api/productos", response_model=schemas.Producto)
def create_producto(producto: schemas.ProductoCreate, db: Session = Depends(get_db), current_user: models.Usuario = Depends(auth.require_roles(["Administrador"]))):
    data = producto.model_dump()
    if not data.get("sku"):
        data["sku"] = _next_sku(db)
    if data.get("estado_almacen"):
        data["estado_almacen"] = _estado_almacen_member(data["estado_almacen"])
    db_producto = models.Producto(**data)
    db.add(db_producto)
    try:
        db.flush()
        _asegurar_stock_almacen(db, db_producto)
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="El SKU ya está en uso")
    db.refresh(db_producto)
    return db_producto

@app.put("/api/productos/{producto_id}", response_model=schemas.Producto)
def update_producto(producto_id: int, producto: schemas.ProductoCreate, db: Session = Depends(get_db), current_user: models.Usuario = Depends(auth.require_roles(["Administrador"]))):
    db_producto = db.query(models.Producto).filter(models.Producto.id == producto_id).first()
    if not db_producto:
        raise HTTPException(status_code=404, detail="Producto no encontrado")
    diferencia_stock = producto.stock - db_producto.stock
    data = producto.model_dump()
    if data.get("estado_almacen"):
        data["estado_almacen"] = _estado_almacen_member(data["estado_almacen"])
    for key, value in data.items():
        setattr(db_producto, key, value)
    if diferencia_stock != 0:
        if diferencia_stock > 0:
            _sumar_stock_almacen(db, db_producto, "Disponible", diferencia_stock)
        else:
            _restar_stock_almacen(db, db_producto, "Disponible", abs(diferencia_stock))
        _registrar_movimiento(
            db, db_producto,
            tipo="AJUSTE",
            cantidad=diferencia_stock,
            observacion="Ajuste de stock desde edición de producto",
            usuario=current_user,
        )
    db.commit()
    db.refresh(db_producto)
    return db_producto

@app.put("/api/productos/{producto_id}/stock", response_model=schemas.Producto)
def update_producto_stock(producto_id: int, cantidad: int, operacion: str = "sumar", db: Session = Depends(get_db), current_user: models.Usuario = Depends(auth.require_roles(["Administrador", "Recepcionista"]))):
    db_producto = db.query(models.Producto).filter(models.Producto.id == producto_id).first()
    if not db_producto:
        raise HTTPException(status_code=404, detail="Producto no encontrado")
    
    if operacion == "restar":
        if db_producto.stock < cantidad:
            raise HTTPException(status_code=400, detail="Stock insuficiente")
        db_producto.stock -= cantidad
        _restar_stock_almacen(db, db_producto, "Disponible", cantidad)
    else:
        db_producto.stock += cantidad
        _sumar_stock_almacen(db, db_producto, "Disponible", cantidad)

    _registrar_movimiento(
        db, db_producto,
        tipo="AJUSTE",
        cantidad=cantidad if operacion == "sumar" else -cantidad,
        observacion=f"Ajuste de stock ({operacion})",
        usuario=current_user,
    )
    db.commit()
    db.refresh(db_producto)
    return db_producto

@app.put("/api/productos/{producto_id}/estado-almacen", response_model=schemas.Producto)
def update_producto_estado_almacen(producto_id: int, request: schemas.CambioEstadoAlmacenRequest, db: Session = Depends(get_db), current_user: models.Usuario = Depends(auth.require_roles(["Administrador", "Recepcionista"]))):
    db_producto = db.query(models.Producto).filter(models.Producto.id == producto_id).first()
    if not db_producto:
        raise HTTPException(status_code=404, detail="Producto no encontrado")

    estados_validos = {e.value: e for e in models.EstadoAlmacen}
    if request.estado not in estados_validos:
        raise HTTPException(status_code=400, detail="Estado de almacén inválido")

    estado_anterior = db_producto.estado_almacen.value if db_producto.estado_almacen else "Disponible"
    if estado_anterior == request.estado:
        raise HTTPException(status_code=400, detail="El producto ya se encuentra en ese estado")

    _asegurar_stock_almacen(db, db_producto)
    origen = _get_stock_almacen(db, db_producto, estado_anterior)
    destino = _get_stock_almacen(db, db_producto, request.estado)
    cantidad = origen.cantidad or 0
    origen.cantidad = 0
    destino.cantidad = (destino.cantidad or 0) + cantidad

    db_producto.estado_almacen = estados_validos[request.estado]
    _registrar_movimiento(
        db, db_producto,
        tipo="CAMBIO_ALMACEN",
        cantidad=cantidad,
        estado_anterior=estado_anterior,
        estado_nuevo=request.estado,
        observacion=request.observacion,
        usuario=current_user,
    )
    db.commit()
    db.refresh(db_producto)
    return db_producto

@app.post("/api/almacenes/mover", response_model=schemas.Producto)
def mover_stock_entre_almacenes(request: schemas.MovimientoAlmacenRequest, db: Session = Depends(get_db), current_user: models.Usuario = Depends(auth.require_roles(["Administrador", "Recepcionista"]))):
    db_producto = db.query(models.Producto).filter(models.Producto.id == request.producto_id).first()
    if not db_producto:
        raise HTTPException(status_code=404, detail="Producto no encontrado")

    if request.cantidad <= 0:
        raise HTTPException(status_code=400, detail="La cantidad debe ser mayor a 0")
    if request.almacen_origen == request.almacen_destino:
        raise HTTPException(status_code=400, detail="El almacén de origen y destino deben ser distintos")
    if not _estado_almacen_member(request.almacen_origen):
        raise HTTPException(status_code=400, detail="Almacén de origen inválido")
    if not _estado_almacen_member(request.almacen_destino):
        raise HTTPException(status_code=400, detail="Almacén de destino inválido")

    origen = _get_stock_almacen(db, db_producto, request.almacen_origen)
    if (origen.cantidad or 0) < request.cantidad:
        raise HTTPException(status_code=400, detail=f"Stock insuficiente en '{request.almacen_origen}' (disponible: {origen.cantidad or 0})")
    destino = _get_stock_almacen(db, db_producto, request.almacen_destino)
    origen.cantidad -= request.cantidad
    destino.cantidad = (destino.cantidad or 0) + request.cantidad

    estado_actual = db_producto.estado_almacen.value if db_producto.estado_almacen else "Disponible"
    if estado_actual == request.almacen_origen and (origen.cantidad or 0) == 0:
        db_producto.estado_almacen = _estado_almacen_member(request.almacen_destino)

    _registrar_movimiento(
        db, db_producto,
        tipo="CAMBIO_ALMACEN",
        cantidad=request.cantidad,
        estado_anterior=request.almacen_origen,
        estado_nuevo=request.almacen_destino,
        observacion=request.observacion,
        usuario=current_user,
    )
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
def read_proveedores(skip: int = 0, limit: int = 100, db: Session = Depends(get_db), current_user: models.Usuario = Depends(auth.require_roles(["Administrador", "Recepcionista"]))):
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

def _crear_catalogo(db, modelo, nombre, tabla):
    duplicado = db.query(modelo).filter(modelo.nombre == nombre).first()
    if duplicado:
        raise HTTPException(status_code=409, detail=f"{tabla} ya registrada")
    nuevo = modelo(nombre=nombre)
    db.add(nuevo)
    db.commit()
    db.refresh(nuevo)
    return nuevo

def _actualizar_catalogo(db, modelo, item_id, nombre, tabla):
    item = db.query(modelo).filter(modelo.id == item_id).first()
    if not item:
        raise HTTPException(status_code=404, detail=f"{tabla} no encontrada")
    duplicado = db.query(modelo).filter(modelo.nombre == nombre, modelo.id != item_id).first()
    if duplicado:
        raise HTTPException(status_code=409, detail=f"{tabla} ya registrada")
    item.nombre = nombre
    db.commit()
    db.refresh(item)
    return item

# --- Categorías ---
@app.get("/api/categorias", response_model=List[schemas.Categoria])
def read_categorias(db: Session = Depends(get_db), current_user: models.Usuario = Depends(auth.require_roles(["Administrador", "Recepcionista"]))):
    return db.query(models.Categoria).order_by(models.Categoria.nombre).all()

@app.post("/api/categorias", response_model=schemas.Categoria)
def create_categoria(data: schemas.CategoriaCreate, db: Session = Depends(get_db), current_user: models.Usuario = Depends(auth.require_roles(["Administrador"]))):
    return _crear_catalogo(db, models.Categoria, data.nombre, "Categoría")

@app.put("/api/categorias/{item_id}", response_model=schemas.Categoria)
def update_categoria(item_id: int, data: schemas.CategoriaCreate, db: Session = Depends(get_db), current_user: models.Usuario = Depends(auth.require_roles(["Administrador"]))):
    return _actualizar_catalogo(db, models.Categoria, item_id, data.nombre, "Categoría")

@app.delete("/api/categorias/{item_id}")
def delete_categoria(item_id: int, db: Session = Depends(get_db), current_user: models.Usuario = Depends(auth.require_roles(["Administrador"]))):
    item = db.query(models.Categoria).filter(models.Categoria.id == item_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Categoría no encontrada")
    db.delete(item)
    db.commit()
    return {"detail": "Categoría eliminada"}

# --- Familias ---
@app.get("/api/familias", response_model=List[schemas.Familia])
def read_familias(db: Session = Depends(get_db), current_user: models.Usuario = Depends(auth.require_roles(["Administrador", "Recepcionista"]))):
    return db.query(models.Familia).order_by(models.Familia.nombre).all()

@app.post("/api/familias", response_model=schemas.Familia)
def create_familia(data: schemas.FamiliaCreate, db: Session = Depends(get_db), current_user: models.Usuario = Depends(auth.require_roles(["Administrador"]))):
    return _crear_catalogo(db, models.Familia, data.nombre, "Familia")

@app.put("/api/familias/{item_id}", response_model=schemas.Familia)
def update_familia(item_id: int, data: schemas.FamiliaCreate, db: Session = Depends(get_db), current_user: models.Usuario = Depends(auth.require_roles(["Administrador"]))):
    return _actualizar_catalogo(db, models.Familia, item_id, data.nombre, "Familia")

@app.delete("/api/familias/{item_id}")
def delete_familia(item_id: int, db: Session = Depends(get_db), current_user: models.Usuario = Depends(auth.require_roles(["Administrador"]))):
    item = db.query(models.Familia).filter(models.Familia.id == item_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Familia no encontrada")
    db.delete(item)
    db.commit()
    return {"detail": "Familia eliminada"}

# --- Marcas ---
@app.get("/api/marcas", response_model=List[schemas.Marca])
def read_marcas(db: Session = Depends(get_db), current_user: models.Usuario = Depends(auth.require_roles(["Administrador", "Recepcionista"]))):
    return db.query(models.Marca).order_by(models.Marca.nombre).all()

@app.post("/api/marcas", response_model=schemas.Marca)
def create_marca(data: schemas.MarcaCreate, db: Session = Depends(get_db), current_user: models.Usuario = Depends(auth.require_roles(["Administrador"]))):
    return _crear_catalogo(db, models.Marca, data.nombre, "Marca")

@app.put("/api/marcas/{item_id}", response_model=schemas.Marca)
def update_marca(item_id: int, data: schemas.MarcaCreate, db: Session = Depends(get_db), current_user: models.Usuario = Depends(auth.require_roles(["Administrador"]))):
    return _actualizar_catalogo(db, models.Marca, item_id, data.nombre, "Marca")

@app.delete("/api/marcas/{item_id}")
def delete_marca(item_id: int, db: Session = Depends(get_db), current_user: models.Usuario = Depends(auth.require_roles(["Administrador"]))):
    item = db.query(models.Marca).filter(models.Marca.id == item_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Marca no encontrada")
    db.delete(item)
    db.commit()
    return {"detail": "Marca eliminada"}

# --- Ingresos de Mercadería (Compras) ---
@app.get("/api/ingresos", response_model=List[schemas.Ingreso])
def read_ingresos(skip: int = 0, limit: int = 100, db: Session = Depends(get_db), current_user: models.Usuario = Depends(auth.require_roles(["Administrador", "Recepcionista"]))):
    return db.query(models.Ingreso).order_by(models.Ingreso.fecha.desc()).offset(skip).limit(limit).all()

@app.post("/api/ingresos", response_model=schemas.Ingreso)
def create_ingreso(ingreso: schemas.IngresoCreate, db: Session = Depends(get_db), current_user: models.Usuario = Depends(auth.require_roles(["Administrador", "Recepcionista"]))):
    proveedor = db.query(models.Proveedor).filter(models.Proveedor.id == ingreso.proveedor_id).first()
    if not proveedor:
        raise HTTPException(status_code=404, detail="Proveedor no encontrado")

    total = 0.0
    productos = []
    for det in ingreso.detalles:
        prod = db.query(models.Producto).filter(models.Producto.id == det.producto_id).first()
        if not prod:
            raise HTTPException(status_code=400, detail=f"Producto ID {det.producto_id} no encontrado")
        if det.cantidad <= 0:
            raise HTTPException(status_code=400, detail="La cantidad debe ser mayor a 0")
        if det.fecha_vencimiento and det.fecha_vencimiento < date.today():
            raise HTTPException(status_code=400, detail=f"La fecha de vencimiento de {prod.nombre} no puede ser anterior a hoy")
        prod.stock += det.cantidad
        _sumar_stock_almacen(db, prod, "Disponible", det.cantidad)
        prod.precio_compra = det.precio_unitario
        if det.precio_venta is not None and det.precio_venta > 0:
            prod.precio = det.precio_venta
        if det.fecha_vencimiento:
            prod.es_perecible = True
            if not prod.fecha_vencimiento or det.fecha_vencimiento < prod.fecha_vencimiento:
                prod.fecha_vencimiento = det.fecha_vencimiento
        productos.append(prod)
        total += det.cantidad * det.precio_unitario

    numero_factura = ingreso.numero_factura
    if not numero_factura and ingreso.serie and ingreso.numero:
        numero_factura = f"{ingreso.serie}-{ingreso.numero}"

    db_ingreso = models.Ingreso(
        proveedor_id=ingreso.proveedor_id,
        tipo_pago=ingreso.tipo_pago,
        tipo_comprobante=ingreso.tipo_comprobante,
        serie=ingreso.serie,
        numero=ingreso.numero,
        numero_factura=numero_factura,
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
            precio_venta=det.precio_venta,
            fecha_vencimiento=det.fecha_vencimiento,
            subtotal=subtotal,
        ))

    for det, prod in zip(ingreso.detalles, productos):
        _registrar_movimiento(
            db, prod,
            tipo="INGRESO",
            cantidad=det.cantidad,
            observacion=f"Ingreso de mercadería de {proveedor.razon_social}",
            referencia=f"Ingreso #{db_ingreso.id}",
            usuario=current_user,
        )

    db.commit()
    db.refresh(db_ingreso)
    return db_ingreso

@app.get("/api/movimientos-stock", response_model=List[schemas.MovimientoStock])
def read_movimientos_stock(skip: int = 0, limit: int = 300, db: Session = Depends(get_db), current_user: models.Usuario = Depends(auth.require_roles(["Administrador", "Recepcionista"]))):
    return db.query(models.MovimientoStock).order_by(models.MovimientoStock.fecha.desc()).offset(skip).limit(limit).all()

@app.delete("/api/ingresos/{ingreso_id}")
def delete_ingreso(ingreso_id: int, db: Session = Depends(get_db), current_user: models.Usuario = Depends(auth.require_roles(["Administrador"]))):
    db_ingreso = db.query(models.Ingreso).filter(models.Ingreso.id == ingreso_id).first()
    if not db_ingreso:
        raise HTTPException(status_code=404, detail="Ingreso no encontrado")

    for det in db_ingreso.detalles:
        prod = db.query(models.Producto).filter(models.Producto.id == det.producto_id).first()
        if prod:
            prod.stock = max(0, prod.stock - det.cantidad)
            row_disp = _get_stock_almacen(db, prod, "Disponible")
            row_disp.cantidad = max(0, (row_disp.cantidad or 0) - det.cantidad)
            _registrar_movimiento(
                db, prod,
                tipo="ANULACION_INGRESO",
                cantidad=-det.cantidad,
                observacion=f"Anulación de ingreso #{db_ingreso.id}",
                referencia=f"Ingreso #{db_ingreso.id}",
                usuario=current_user,
            )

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
            raise HTTPException(status_code=400, detail="Debe indicar el DNI o Carnet de Extranjería para emitir Boleta")
        es_dni = doc.isdigit() and len(doc) == 8
        es_ce = doc.isdigit() and len(doc) == 12 and doc.startswith("20")
        if not (es_dni or es_ce):
            raise HTTPException(status_code=400, detail="Documento inválido: DNI (8 dígitos) o Carnet de Extranjería (12 dígitos, inicia con 20)")

    # Validar y aplicar Nota de Crédito (canje en tienda)
    monto_nota = 0.0
    nota_credito = None
    if venta.nota_credito_id:
        nota_credito = db.query(models.NotaCredito).filter(models.NotaCredito.id == venta.nota_credito_id).first()
        if not nota_credito:
            raise HTTPException(status_code=400, detail="Nota de crédito no encontrada")
        if nota_credito.estado != "ACTIVA":
            raise HTTPException(status_code=400, detail="La nota de crédito no está activa")
        if nota_credito.fecha_vencimiento and nota_credito.fecha_vencimiento < datetime.utcnow():
            raise HTTPException(status_code=400, detail="La nota de crédito está vencida")
        if venta.cliente_id and nota_credito.cliente_id and nota_credito.cliente_id != venta.cliente_id:
            raise HTTPException(status_code=400, detail="La nota de crédito pertenece a otro cliente")
        if (nota_credito.saldo or 0) <= 0:
            raise HTTPException(status_code=400, detail="La nota de crédito no tiene saldo disponible")

    # Calculate total and check stock / caducidad
    hoy = date.today()
    total = 0.0
    for det in venta.detalles:
        prod = db.query(models.Producto).filter(models.Producto.id == det.producto_id).first()
        if not prod or prod.stock < det.cantidad:
            db.rollback()
            raise HTTPException(status_code=400, detail=f"Stock insuficiente para el producto ID {det.producto_id}")
        if prod.fecha_vencimiento and prod.fecha_vencimiento < hoy:
            nombre_producto = prod.nombre
            db.rollback()
            raise HTTPException(status_code=400, detail=f"El producto '{nombre_producto}' está vencido y no puede venderse")
        if prod.estado_almacen and prod.estado_almacen != models.EstadoAlmacen.DISPONIBLE:
            nombre_producto = prod.nombre
            estado_actual = prod.estado_almacen.value if hasattr(prod.estado_almacen, "value") else str(prod.estado_almacen)
            db.rollback()
            raise HTTPException(status_code=400, detail=f"El producto '{nombre_producto}' está en estado '{estado_actual}' y no puede venderse")
        stock_disp = _get_stock_almacen(db, prod, "Disponible")
        if (stock_disp.cantidad or 0) < det.cantidad:
            db.rollback()
            raise HTTPException(status_code=400, detail=f"Stock insuficiente en almacén 'Disponible' para el producto ID {det.producto_id} (disponible: {stock_disp.cantidad or 0})")
        prod.stock -= det.cantidad
        stock_disp.cantidad -= det.cantidad
        total += det.cantidad * det.precio_unitario

    # Aplicar descuento por nota de crédito
    if nota_credito:
        monto_nota = min(total, nota_credito.saldo)
        total = round(total - monto_nota, 2)
        nota_credito.saldo = round(nota_credito.saldo - monto_nota, 2)
        if nota_credito.saldo <= 0:
            nota_credito.estado = "CANJEADA"

    # Generar código de recojo y numeración de comprobante (BA64 / FA64)
    codigo_recojo = _generar_codigo_recojo(db)
    serie, numero = _siguiente_comprobante(db, venta.tipo_comprobante)

    db_venta = models.Venta(
        cliente_id=venta.cliente_id,
        usuario_id=current_user.id,
        metodo_pago=venta.metodo_pago,
        tipo_comprobante=venta.tipo_comprobante,
        documento_fiscal=doc,
        serie=serie,
        numero=numero,
        total=total,
        monto_nota=monto_nota,
        nota_credito_id=nota_credito.id if nota_credito else None,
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
        prod = db.query(models.Producto).filter(models.Producto.id == det.producto_id).first()
        if prod:
            _registrar_movimiento(
                db, prod,
                tipo="VENTA",
                cantidad=-det.cantidad,
                observacion=f"Venta {db_venta.tipo_comprobante} {db_venta.documento_fiscal}",
                referencia=f"Venta #{db_venta.id}",
                usuario=current_user,
            )
    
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

def _siguiente_comprobante(db, tipo_comprobante):
    """Asigna el siguiente número de comprobante según su serie (BA64 boleta / FA64 factura)."""
    serie = "FA64" if tipo_comprobante == "Factura" else "BA64"
    fila = db.query(models.ComprobanteSeq).filter(models.ComprobanteSeq.serie == serie).first()
    if not fila:
        ultimo = 0
        for v in db.query(models.Venta.serie, models.Venta.numero).filter(models.Venta.serie == serie).all():
            if v.numero and v.numero.isdigit():
                ultimo = max(ultimo, int(v.numero))
        fila = models.ComprobanteSeq(serie=serie, ultimo_numero=ultimo)
        db.add(fila)
        db.flush()
    fila.ultimo_numero += 1
    return serie, f"{fila.ultimo_numero:010d}"

def _generar_codigo_nota(db):
    import secrets, string
    for _ in range(50):
        codigo = "NC-" + "".join(secrets.choice(string.ascii_uppercase + string.digits) for _ in range(6))
        if not db.query(models.NotaCredito).filter(models.NotaCredito.codigo == codigo).first():
            return codigo
    return f"NC-{db.query(models.NotaCredito).count() + 1:06d}"

def _revertir_stock_venta(db, db_venta, usuario=None, tipo="DEVOLUCION"):
    """Devuelve al almacén 'Disponible' el stock de una venta (anulación o devolución)."""
    for det in db_venta.detalles:
        prod = db.query(models.Producto).filter(models.Producto.id == det.producto_id).first()
        if not prod:
            continue
        prod.stock += det.cantidad
        _sumar_stock_almacen(db, prod, "Disponible", det.cantidad)
        _registrar_movimiento(
            db, prod,
            tipo=tipo,
            cantidad=det.cantidad,
            observacion=f"Reverso de venta #{db_venta.id}",
            referencia=f"Venta #{db_venta.id}",
            usuario=usuario,
        )

@app.get("/api/ventas", response_model=List[schemas.Venta])
def read_ventas(skip: int = 0, limit: int = 100, db: Session = Depends(get_db), current_user: models.Usuario = Depends(auth.require_roles(["Administrador", "Veterinario", "Recepcionista"]))):
    return db.query(models.Venta).order_by(models.Venta.fecha.desc()).offset(skip).limit(limit).all()

@app.get("/api/ventas/mias", response_model=List[schemas.Venta])
def read_mis_ventas(db: Session = Depends(get_db), current_user: models.Usuario = Depends(auth.require_roles(["Cliente"]))):
    cliente = db.query(models.Cliente).filter(models.Cliente.usuario_id == current_user.id).first()
    if not cliente:
        raise HTTPException(status_code=404, detail="No existe un perfil de cliente asociado a este usuario")
    return db.query(models.Venta).filter(models.Venta.cliente_id == cliente.id).order_by(models.Venta.fecha.desc()).all()

@app.get("/api/ventas/{venta_id}", response_model=schemas.Venta)
def read_venta_detalle(venta_id: int, db: Session = Depends(get_db), current_user: models.Usuario = Depends(auth.require_roles(["Administrador", "Veterinario", "Recepcionista", "Cliente"]))):
    db_venta = db.query(models.Venta).filter(models.Venta.id == venta_id).first()
    if not db_venta:
        raise HTTPException(status_code=404, detail="Venta no encontrada")
    if current_user.rol == models.RolEnum.CLIENTE:
        cliente = db.query(models.Cliente).filter(models.Cliente.usuario_id == current_user.id).first()
        if not cliente or db_venta.cliente_id != cliente.id:
            raise HTTPException(status_code=403, detail="No tienes acceso a esta venta")
    return db_venta

@app.put("/api/ventas/{venta_id}/estado", response_model=schemas.Venta)
def update_venta_estado(venta_id: int, estado: str, db: Session = Depends(get_db), current_user: models.Usuario = Depends(auth.require_roles(["Administrador", "Recepcionista"]))):
    db_venta = db.query(models.Venta).filter(models.Venta.id == venta_id).first()
    if not db_venta:
        raise HTTPException(status_code=404, detail="Venta no encontrada")
    try:
        nuevo_estado = getattr(models.VentaEstado, estado.upper())
    except AttributeError:
        raise HTTPException(status_code=400, detail="Estado inválido")

    actual = db_venta.estado
    transiciones = {
        models.VentaEstado.PENDIENTE: {models.VentaEstado.CONFIRMADA, models.VentaEstado.CANCELADA},
        models.VentaEstado.CONFIRMADA: {models.VentaEstado.ENTREGADA, models.VentaEstado.CANCELADA},
        models.VentaEstado.ENTREGADA: set(),
        models.VentaEstado.ANULACION_SOLICITADA: {models.VentaEstado.CANCELADA, models.VentaEstado.CONFIRMADA},
    }
    permitidos = transiciones.get(actual, set())
    if nuevo_estado not in permitidos:
        raise HTTPException(status_code=400, detail=f"No se puede pasar de '{actual.value}' a '{nuevo_estado.value}'")

    if nuevo_estado == models.VentaEstado.CANCELADA:
        _revertir_stock_venta(db, db_venta, usuario=current_user, tipo="ANULACION_VENTA")
    db_venta.estado = nuevo_estado
    db.commit()
    db.refresh(db_venta)
    return db_venta

@app.post("/api/ventas/{venta_id}/solicitar-anulacion", response_model=schemas.Venta)
def solicitar_anulacion(venta_id: int, db: Session = Depends(get_db), current_user: models.Usuario = Depends(auth.require_roles(["Cliente"]))):
    db_venta = db.query(models.Venta).filter(models.Venta.id == venta_id).first()
    if not db_venta:
        raise HTTPException(status_code=404, detail="Venta no encontrada")
    cliente = db.query(models.Cliente).filter(models.Cliente.usuario_id == current_user.id).first()
    if not cliente or db_venta.cliente_id != cliente.id:
        raise HTTPException(status_code=403, detail="No tienes acceso a esta venta")
    if db_venta.estado not in (models.VentaEstado.PENDIENTE, models.VentaEstado.CONFIRMADA):
        raise HTTPException(status_code=400, detail="Solo puedes solicitar anulación si la compra aún no ha sido entregada")
    db_venta.estado = models.VentaEstado.ANULACION_SOLICITADA
    db.commit()
    db.refresh(db_venta)
    return db_venta

@app.post("/api/ventas/{venta_id}/devolver", response_model=schemas.Venta)
def devolver_venta(venta_id: int, request: schemas.DevolucionRequest, db: Session = Depends(get_db), current_user: models.Usuario = Depends(auth.require_roles(["Administrador", "Recepcionista"]))):
    db_venta = db.query(models.Venta).filter(models.Venta.id == venta_id).first()
    if not db_venta:
        raise HTTPException(status_code=404, detail="Venta no encontrada")
    if db_venta.estado != models.VentaEstado.ENTREGADA:
        raise HTTPException(status_code=400, detail="Solo se pueden devolver compras ya entregadas")
    if request.tipo not in ("EXTORNO", "NOTA_CREDITO"):
        raise HTTPException(status_code=400, detail="Tipo de devolución inválido (EXTORNO o NOTA_CREDITO)")

    monto = round(request.monto if request.monto and request.monto > 0 else db_venta.total, 2)
    nota_id = None
    if request.tipo == "NOTA_CREDITO":
        nota = models.NotaCredito(
            codigo=_generar_codigo_nota(db),
            cliente_id=db_venta.cliente_id,
            venta_id=db_venta.id,
            monto=monto,
            saldo=monto,
            fecha_vencimiento=datetime.utcnow() + timedelta(days=180),
            estado="ACTIVA",
            motivo=request.motivo,
        )
        db.add(nota)
        db.flush()
        nota_id = nota.id

    db.add(models.Devolucion(
        venta_id=db_venta.id,
        cliente_id=db_venta.cliente_id,
        tipo=request.tipo,
        monto=monto,
        motivo=request.motivo,
        usuario_id=current_user.id,
        nota_credito_id=nota_id,
    ))

    _revertir_stock_venta(db, db_venta, usuario=current_user)
    db.commit()
    db.refresh(db_venta)
    return db_venta

@app.get("/api/notas-credito", response_model=List[schemas.NotaCredito])
def read_notas_credito(skip: int = 0, limit: int = 100, db: Session = Depends(get_db), current_user: models.Usuario = Depends(auth.require_roles(["Administrador", "Recepcionista", "Cliente"]))):
    query = db.query(models.NotaCredito)
    if current_user.rol == models.RolEnum.CLIENTE:
        cliente = db.query(models.Cliente).filter(models.Cliente.usuario_id == current_user.id).first()
        if not cliente:
            return []
        query = query.filter(models.NotaCredito.cliente_id == cliente.id)
    return query.order_by(models.NotaCredito.fecha_emision.desc()).offset(skip).limit(limit).all()

@app.get("/api/devoluciones", response_model=List[schemas.Devolucion])
def read_devoluciones(skip: int = 0, limit: int = 100, db: Session = Depends(get_db), current_user: models.Usuario = Depends(auth.require_roles(["Administrador", "Recepcionista"]))):
    return db.query(models.Devolucion).order_by(models.Devolucion.fecha.desc()).offset(skip).limit(limit).all()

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
        _restar_stock_almacen(db, producto, "Disponible", 1)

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
def reporte_ventas(fecha_inicio: Optional[str] = None, fecha_fin: Optional[str] = None, db: Session = Depends(get_db), current_user: models.Usuario = Depends(auth.require_roles(["Administrador", "Recepcionista"]))):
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
def reporte_productos(fecha_inicio: Optional[str] = None, fecha_fin: Optional[str] = None, db: Session = Depends(get_db), current_user: models.Usuario = Depends(auth.require_roles(["Administrador", "Recepcionista"]))):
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
def reporte_citas(fecha_inicio: Optional[str] = None, fecha_fin: Optional[str] = None, db: Session = Depends(get_db), current_user: models.Usuario = Depends(auth.require_roles(["Administrador", "Recepcionista"]))):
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
def reporte_demografia(db: Session = Depends(get_db), current_user: models.Usuario = Depends(auth.require_roles(["Administrador", "Recepcionista"]))):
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

RESET_TOKEN_MINUTOS_VALIDEZ = 30

def _modo_demo_recuperacion():
    """En modo dev (examen/demo) el token se devuelve al frontend directamente
    para no depender de un correo real. En producción se manda por SMTP."""
    return os.getenv("APP_ENV", "dev").lower() != "prod"

def _buscar_usuario_por_email(db: Session, email: str):
    """Encuentra el Usuario asociado a un email (del personal o de un cliente)."""
    email_lower = email.strip().lower()
    usuario = db.query(models.Usuario).filter(func.lower(models.Usuario.email) == email_lower).first()
    if usuario:
        return usuario
    cliente = db.query(models.Cliente).filter(func.lower(models.Cliente.email) == email_lower).first()
    if cliente and cliente.usuario_id:
        return db.query(models.Usuario).filter(models.Usuario.id == cliente.usuario_id).first()
    return None

def _guardar_correo_reset(usuario: models.Usuario, link: str):
    """Simula el envío de correo guardándolo como archivo HTML (entorno local)."""
    emails_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "emails")
    os.makedirs(emails_dir, exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    ruta = os.path.join(emails_dir, f"reset_{usuario.username}_{ts}.html")
    html = f"""<!DOCTYPE html>
<html lang="es">
<head><meta charset="utf-8"><title>Recuperar contraseña - Sirbull Pet Clinic</title></head>
<body style="font-family:Arial,sans-serif;background:#f5f5f5;padding:24px">
  <div style="max-width:520px;margin:auto;background:#fff;border-radius:12px;padding:28px;border:1px solid #e5e7eb">
    <h2 style="margin:0 0 12px;color:#065f46">Recuperación de contraseña</h2>
    <p style="color:#374151">Hola <b>{usuario.username}</b>, recibimos una solicitud para restablecer tu contraseña.</p>
    <p style="color:#374151">El enlace es válido por <b>{RESET_TOKEN_MINUTOS_VALIDEZ} minutos</b>. Si no fuiste tú, ignora este correo.</p>
    <p style="text-align:center;margin:24px 0">
      <a href="{link}" style="background:#047857;color:#fff;padding:12px 22px;border-radius:10px;text-decoration:none;font-weight:bold">Restablecer contraseña</a>
    </p>
    <p style="font-size:12px;color:#9ca3af">Sirbull Pet Clinic</p>
  </div>
</body>
</html>"""
    with open(ruta, "w", encoding="utf-8") as f:
        f.write(html)
    print(f"[RECUPERACIÓN] Correo guardado en: {ruta}")

@app.post("/api/recuperar-password")
def recuperar_password(request: schemas.RecuperarPasswordRequest, db: Session = Depends(get_db)):
    # Buscamos si existe un usuario (staff o cliente) con ese email.
    usuario = _buscar_usuario_por_email(db, request.email)

    # Práctica recomendada de seguridad: devolver SIEMPRE el mismo mensaje
    # exista o no el email en la BD, para evitar "Account Enumeration".
    if not usuario or not usuario.is_active:
        return {"detail": "Si el correo está registrado, recibirás un enlace de recuperación."}

    # Invalidamos tokens anteriores aún no usados de este usuario.
    db.query(models.PasswordResetToken).filter(
        models.PasswordResetToken.usuario_id == usuario.id,
        models.PasswordResetToken.used == False  # noqa: E712
    ).update({"used": True})

    # Generamos token aleatorio y guardamos SOLO su hash (no el token en claro).
    token = secrets.token_urlsafe(32)
    db.add(models.PasswordResetToken(
        usuario_id=usuario.id,
        token_hash=hashlib.sha256(token.encode("utf-8")).hexdigest(),
        expires_at=datetime.utcnow() + timedelta(minutes=RESET_TOKEN_MINUTOS_VALIDEZ)
    ))
    db.commit()

    frontend_url = os.getenv("FRONTEND_URL", "http://localhost:5173")
    link = f"{frontend_url}/reset-password?token={token}"
    _guardar_correo_reset(usuario, link)
    print(f"[RECUPERACIÓN] Usuario: {usuario.username} | Enlace: {link}")

    if _modo_demo_recuperacion():
        return {"detail": "Enlace generado correctamente.", "reset_token": token, "reset_url": link}
    return {"detail": "Si el correo está registrado, recibirás un enlace de recuperación."}

@app.post("/api/reset-password")
def reset_password(request: schemas.ResetPasswordRequest, db: Session = Depends(get_db)):
    token_hash = hashlib.sha256(request.token.encode("utf-8")).hexdigest()
    reset = db.query(models.PasswordResetToken).filter(
        models.PasswordResetToken.token_hash == token_hash
    ).first()

    if not reset or reset.used:
        raise HTTPException(status_code=400, detail="El enlace es inválido o ya fue utilizado.")
    if reset.expires_at < datetime.utcnow():
        raise HTTPException(status_code=400, detail="El enlace ha expirado. Solicita uno nuevo.")

    usuario = db.query(models.Usuario).filter(models.Usuario.id == reset.usuario_id).first()
    if not usuario:
        raise HTTPException(status_code=400, detail="El enlace es inválido.")

    usuario.hashed_password = auth.get_password_hash(request.new_password)
    reset.used = True
    db.add_all([usuario, reset])
    db.commit()
    return {"detail": "Contraseña actualizada correctamente. Ya puedes iniciar sesión."}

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
