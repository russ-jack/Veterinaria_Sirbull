"""Respaldo de la base de datos Sirbull (RNF-004).

Copia la base de datos SQLite a backend/backups/ con marca de tiempo.
Uso manual:
    python backup.py
También puede programarse como tarea periódica (cron / Task Scheduler).
"""
import shutil
import os
import sys
from datetime import datetime

BACKEND_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.getenv("DB_PATH", os.path.join(BACKEND_DIR, "veterinaria.db"))
BACKUP_DIR = os.getenv("BACKUP_DIR", os.path.join(BACKEND_DIR, "backups"))
RETENTION_DAYS = int(os.getenv("BACKUP_RETENTION_DAYS", "30"))


def crear_respaldo():
    if not os.path.exists(DB_PATH):
        print(f"[ERROR] No se encontró la base de datos en: {DB_PATH}")
        return 1

    os.makedirs(BACKUP_DIR, exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    destino = os.path.join(BACKUP_DIR, f"veterinaria_backup_{timestamp}.db")

    shutil.copy2(DB_PATH, destino)
    print(f"[OK] Respaldo creado: {destino}")

    _limpiar_antiguos()
    return 0


def _limpiar_antiguos():
    """Elimina respaldos con más de RETENTION_DAYS de antigüedad."""
    import time

    ahora = time.time()
    limite = RETENTION_DAYS * 86400
    for nombre in os.listdir(BACKUP_DIR):
        if not nombre.startswith("veterinaria_backup_"):
            continue
        ruta = os.path.join(BACKUP_DIR, nombre)
        try:
            if ahora - os.path.getmtime(ruta) > limite:
                os.remove(ruta)
                print(f"[OK] Respaldo antiguo eliminado: {nombre}")
        except OSError as exc:
            print(f"[WARN] No se pudo eliminar {nombre}: {exc}")


if __name__ == "__main__":
    sys.exit(crear_respaldo())
