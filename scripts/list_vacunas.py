from backend.database import SessionLocal
from backend import models

s = SessionLocal()
mascotas = s.query(models.Mascota).all()
if not mascotas:
    print('No hay mascotas en la BD')
else:
    for m in mascotas:
        print(f"Mascota {m.id}: {m.nombre} (cliente_id={m.cliente_id})")
        vacunas = getattr(m, 'vacunas', None)
        if vacunas:
            for v in vacunas:
                print(f"  Vacuna {v.id}: {v.tipo} - {v.fecha_aplicacion}")
        else:
            print('  Sin vacunas')
