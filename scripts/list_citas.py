import sys, os
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from backend.database import SessionLocal
from backend import models
from datetime import datetime, timedelta

if __name__ == '__main__':
    db = SessionLocal()
    try:
        ahora = datetime.utcnow()
        fin = ahora + timedelta(days=7)
        citas = db.query(models.Cita).filter(models.Cita.fecha_hora >= ahora, models.Cita.fecha_hora <= fin).order_by(models.Cita.fecha_hora).all()
        out = []
        for c in citas:
            out.append({
                'id': c.id,
                'fecha_hora': c.fecha_hora.isoformat(),
                'estado': c.estado.value if hasattr(c.estado, 'value') else str(c.estado),
                'mascota_id': c.mascota_id,
                'mascota_nombre': c.mascota.nombre if c.mascota else None
            })
        import json
        print(json.dumps(out, indent=2, ensure_ascii=False))
    finally:
        db.close()
