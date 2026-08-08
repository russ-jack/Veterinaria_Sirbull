import datetime
from sqlalchemy.orm import Session
from database import SessionLocal, engine
from models import Base, Usuario, RolEnum, Cliente, Mascota, Producto, Proveedor
from auth import get_password_hash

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


# Catálogo ampliado de productos para la tienda (idempotente: solo inserta códigos nuevos)
CATALOGO_PRODUCTOS = [
    # ── Alimento para Perros · Comida Seca ──
    dict(codigo="P003", nombre="Purina Pro Plan Adulto Raza Mediana 10kg", precio=145.0, stock=15, stock_minimo=3, descripcion="Croquetas premium para perros adultos de raza mediana."),
    dict(codigo="P004", nombre="Royal Canin Labrador Adulto 12kg", precio=210.0, stock=12, stock_minimo=3, descripcion="Comida seca especializada para Labrador Adulto."),
    dict(codigo="P005", nombre="Pedigree Comida Seca Adulto Carne 15kg", precio=132.5, stock=18, stock_minimo=4, descripcion="Croquetas con carne para perros adultos."),
    dict(codigo="P006", nombre="Hill's Science Diet Adulto 10kg", precio=198.0, stock=8, stock_minimo=2, descripcion="Nutrición científica para perros adultos."),
    dict(codigo="P007", nombre="Optimum Adulto Raza Pequeña 8kg", precio=112.0, stock=20, stock_minimo=4, descripcion="Croquetas para perros adultos de razas pequeñas."),

    # ── Alimento para Perros · Comida Húmeda ──
    dict(codigo="P008", nombre="Pedigree Comida Húmeda Carne en Lata 400g", precio=8.5, stock=40, stock_minimo=10, descripcion="Lata húmeda con carne para perros."),
    dict(codigo="P009", nombre="Pedigree Sobres Húmedos Pollo y Verduras 12u", precio=34.0, stock=30, stock_minimo=8, descripcion="Sobres húmedos de pollo para perros."),
    dict(codigo="P010", nombre="Purina Pro Plan Comida Húmeda Cachorro 6 latas", precio=52.0, stock=16, stock_minimo=4, descripcion="Alimento húmedo para cachorros en latas."),

    # ── Alimento para Gatos ──
    dict(codigo="P011", nombre="Whiskas Adulto Pescado 1.5kg", precio=48.0, stock=25, stock_minimo=5, descripcion="Comida seca para gatos adultos, sabor pescado."),
    dict(codigo="P012", nombre="Whiskas Sobres Pollo 12u", precio=30.0, stock=28, stock_minimo=6, descripcion="Sobres húmedos de pollo para gatos."),
    dict(codigo="P013", nombre="Royal Canin Gato Adulto 2kg", precio=92.0, stock=14, stock_minimo=3, descripcion="Comida seca para gatos adultos."),
    dict(codigo="P014", nombre="Purina Cat Chow Adulto 3kg", precio=55.0, stock=22, stock_minimo=5, descripcion="Croquetas balanceadas para gatos adultos."),

    # ── Golosinas y Snacks ──
    dict(codigo="P015", nombre="Bocaditos de Res Premium 500g", precio=22.0, stock=35, stock_minimo=8, descripcion="Bocaditos de res para premiar a tu perro."),
    dict(codigo="P016", nombre="Galletas Caninas Sabor Hueso 400g", precio=18.5, stock=30, stock_minimo=6, descripcion="Galletas crujientes sabor hueso."),
    dict(codigo="P017", nombre="Premio Dental Fresh 30u", precio=27.0, stock=26, stock_minimo=6, descripcion="Premios que ayudan a la limpieza dental."),
    dict(codigo="P018", nombre="Snack de Pollo Deshidratado 200g", precio=24.5, stock=18, stock_minimo=4, descripcion="Snack natural de pollo deshidratado."),

    # ── Higiene · Champús y Jabones ──
    dict(codigo="P019", nombre="Champú Antipulgas y Garrapatas 500ml", precio=38.0, stock=20, stock_minimo=5, descripcion="Champú que ayuda a eliminar pulgas y garrapatas."),
    dict(codigo="P020", nombre="Jabón Neutro para Mascotas 250g", precio=15.0, stock=24, stock_minimo=5, descripcion="Jabón suave de pH neutro."),
    dict(codigo="P021", nombre="Shampoo Seco Avena y Miel 300ml", precio=32.0, stock=17, stock_minimo=4, descripcion="Shampoo sin agua con avena y miel."),
    dict(codigo="P022", nombre="Champú Acondicionador para Gatos 350ml", precio=35.0, stock=15, stock_minimo=4, descripcion="Champú suave especial para gatos."),

    # ── Higiene · Cepillos y Peines ──
    dict(codigo="P023", nombre="Cepillo Cepilladora de Goma", precio=21.0, stock=30, stock_minimo=6, descripcion="Cepilladora de goma para retirar pelo muerto."),
    dict(codigo="P024", nombre="Peine Anti Pulgas Acero Inoxidable", precio=19.5, stock=28, stock_minimo=6, descripcion="Peine de acero para eliminar pulgas y enredos."),
    dict(codigo="P025", nombre="Cepillo Cepillador para Cachorro", precio=17.0, stock=22, stock_minimo=5, descripcion="Cepillo suave ideal para cachorros."),

    # ── Farmacia · Vacunas ──
    dict(codigo="P026", nombre="Vacuna Triple Felina", precio=55.0, stock=12, stock_minimo=3, descripcion="Vacuna triple felina (RCP)."),
    dict(codigo="P027", nombre="Vacuna Polivalente Canina", precio=60.0, stock=14, stock_minimo=3, descripcion="Vacuna polivalente canina."),

    # ── Farmacia · Medicamentos ──
    dict(codigo="P028", nombre="Antibiótico Amoxicilina 100ml", precio=42.0, stock=10, stock_minimo=3, descripcion="Suspensión antibiótica de amoxicilina."),
    dict(codigo="P029", nombre="Jeringa Descartable 5ml x10", precio=12.5, stock=50, stock_minimo=10, descripcion="Jeringas descartables de 5 ml."),
    dict(codigo="P030", nombre="Carprofeno Analgesico 25mg x10", precio=48.0, stock=12, stock_minimo=3, descripcion="Analgésico y antiinflamatorio canino."),

    # ── Farmacia · Desparasitantes ──
    dict(codigo="P031", nombre="NexGard Tableta Antipulgas 10kg", precio=85.0, stock=16, stock_minimo=4, descripcion="Tableta mensual contra pulgas y garrapatas."),
    dict(codigo="P032", nombre="Bravecto Antipulgas y Garrapatas 20kg", precio=120.0, stock=9, stock_minimo=2, descripcion="Protección de 3 meses contra pulgas y garrapatas."),
    dict(codigo="P033", nombre="Desparasitante Interno Amplio Espectro 6 tab", precio=32.0, stock=20, stock_minimo=5, descripcion="Desparasitante interno de amplio espectro."),
    dict(codigo="P034", nombre="Advantage Antipulgas Spot-On 4 pipetas", precio=75.0, stock=13, stock_minimo=3, descripcion="Pipetas antipulgas para gatos y perros."),

    # ── Juguetes · Pelotas ──
    dict(codigo="P035", nombre="Pelota Kong Clásica Roja", precio=29.0, stock=25, stock_minimo=5, descripcion="Pelota resistente y saltarina de caucho."),
    dict(codigo="P036", nombre="Pelota con Sonaja 2u", precio=16.5, stock=32, stock_minimo=6, descripcion="Pelotas con sonaja para jugar."),
    dict(codigo="P037", nombre="Pelota Tennis Reforzada para Perros", precio=14.0, stock=36, stock_minimo=6, descripcion="Pelotas tipo tennis resistentes a mordidas."),

    # ── Juguetes · Cuerdas y Huesos ──
    dict(codigo="P038", nombre="Hueso de Goma Masticable Mediano", precio=23.0, stock=27, stock_minimo=5, descripcion="Hueso de goma resistente para masticar."),
    dict(codigo="P039", nombre="Cuerda Trenzada de Algodón 2 nudos", precio=20.0, stock=30, stock_minimo=6, descripcion="Cuerda de algodón trenzada con nudos."),
    dict(codigo="P040", nombre="Mordedor Dental con Sabor a Pollo", precio=19.0, stock=24, stock_minimo=5, descripcion="Mordedor con sabor que ayuda a la higiene dental."),
    dict(codigo="P041", nombre="Juguete Squeaky Pollito de Peluche", precio=22.5, stock=18, stock_minimo=4, descripcion="Juguete de peluche que emite sonido."),

    # ── Accesorios · Correas y Collares ──
    dict(codigo="P042", nombre="Correa Retráctil 5m Nylon", precio=45.0, stock=20, stock_minimo=5, descripcion="Correa retráctil de 5 metros."),
    dict(codigo="P043", nombre="Collar Ajustable Nylon Reflectante", precio=16.0, stock=34, stock_minimo=6, descripcion="Collar de nylon ajustable y reflectante."),
    dict(codigo="P044", nombre="Arnés Pechera Perro Mediano", precio=38.0, stock=15, stock_minimo=4, descripcion="Arnés de pechera cómodo para paseos."),

    # ── Accesorios · Camas y Mantas ──
    dict(codigo="P045", nombre="Cama Ortopédica Mediana Antideslizante", precio=89.0, stock=10, stock_minimo=3, descripcion="Cama ortopédica con base antideslizante."),
    dict(codigo="P046", nombre="Manta de Felpa Suave 90x60", precio=34.0, stock=20, stock_minimo=5, descripcion="Manta de felpa para mascotas."),
    dict(codigo="P047", nombre="Colchón Suave para Perro y Gato", precio=65.0, stock=12, stock_minimo=3, descripcion="Colchón mullido de espuma."),
]


def seed_productos():
    """Agrega el catálogo ampliado de la tienda sin duplicar códigos existentes."""
    db = SessionLocal()
    try:
        existentes = {c for (c,) in db.query(Producto.codigo).all()}
        nuevos = [p for p in CATALOGO_PRODUCTOS if p["codigo"] not in existentes]
        for p in nuevos:
            db.add(Producto(**p))
        db.commit()
        print(f"Productos: {len(nuevos)} nuevos creados ({len(existentes)} ya existentes).")
    finally:
        db.close()


if __name__ == "__main__":
    seed_db()
    seed_productos()
