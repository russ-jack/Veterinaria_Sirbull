import datetime
from sqlalchemy.orm import Session
from database import SessionLocal, engine
from models import Base, Usuario, RolEnum, Cliente, Mascota, Producto, Proveedor
from passlib.context import CryptContext

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

def get_password_hash(password):
    return pwd_context.hash(password)

def seed_db():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    
    # Check if we already have data
    if db.query(Usuario).first():
        print("La base de datos ya contiene datos.")
        db.close()
        return

    print("Iniciando seed de datos...")
    
    # 1. Usuarios
    admin = Usuario(username="admin", hashed_password=get_password_hash("admin123"), rol=RolEnum.ADMIN)
    vet = Usuario(username="vet", hashed_password=get_password_hash("vet123"), rol=RolEnum.VETERINARIO)
    recep = Usuario(username="recep", hashed_password=get_password_hash("recep123"), rol=RolEnum.RECEPCIONISTA)
    
    cliente_user1 = Usuario(username="jperez", hashed_password=get_password_hash("cliente123"), rol=RolEnum.CLIENTE)
    cliente_user2 = Usuario(username="mlopez", hashed_password=get_password_hash("cliente123"), rol=RolEnum.CLIENTE)
    
    db.add_all([admin, vet, recep, cliente_user1, cliente_user2])
    db.commit()

    # 2. Clientes y Mascotas
    cliente1 = Cliente(dni="12345678", nombre="Juan Perez", telefono="999888777", email="juan@example.com", usuario_id=cliente_user1.id)
    cliente2 = Cliente(dni="87654321", nombre="Maria Lopez", telefono="999111222", email="maria@example.com", usuario_id=cliente_user2.id)
    db.add_all([cliente1, cliente2])
    db.commit()
    db.refresh(cliente1)
    db.refresh(cliente2)

    mascota1 = Mascota(nombre="Firulais", especie="Perro", raza="Labrador", fecha_nacimiento=datetime.date(2020, 5, 10), cliente_id=cliente1.id)
    mascota2 = Mascota(nombre="Michi", especie="Gato", raza="Siames", cliente_id=cliente1.id)
    mascota3 = Mascota(nombre="Rex", especie="Perro", raza="Pastor Aleman", cliente_id=cliente2.id)
    db.add_all([mascota1, mascota2, mascota3])
    db.commit()

    # 3. Proveedores y Productos
    prov1 = Proveedor(ruc="20101010101", nombre="Distribuidora Vet SAC", telefono="01234567")
    db.add(prov1)
    db.commit()

    prod1 = Producto(codigo="P001", nombre="Vacuna Antirrabica", precio=50.0, stock=20, stock_minimo=5)
    prod2 = Producto(codigo="P002", nombre="Comida DogChow 15kg", precio=120.0, stock=10, stock_minimo=3)
    db.add_all([prod1, prod2])
    db.commit()

    # 4. Cita de ejemplo
    from models import Cita, EstadoCita
    cita1 = Cita(
        fecha_hora=datetime.datetime.now() + datetime.timedelta(days=1),
        motivo="Vacunacion Anual",
        estado=EstadoCita.PROGRAMADA,
        mascota_id=mascota1.id
    )
    cita2 = Cita(
        fecha_hora=datetime.datetime.now(),
        motivo="Consulta General",
        estado=EstadoCita.COMPLETADA,
        mascota_id=mascota2.id
    )
    db.add_all([cita1, cita2])
    db.commit()

    print("Seed completado exitosamente.")
    db.close()

if __name__ == "__main__":
    seed_db()
