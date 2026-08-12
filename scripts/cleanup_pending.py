import sqlite3, os, json

DB_PATH = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'veterinaria.db'))

def main():
    if not os.path.exists(DB_PATH):
        print('DB file not found:', DB_PATH)
        return
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    try:
        # List pending citas older than 24 hours
        cur.execute("SELECT id, fecha_hora, estado, mascota_id FROM citas WHERE estado = 'PENDIENTE' AND fecha_hora < datetime('now', '-24 hours') ORDER BY fecha_hora")
        rows = cur.fetchall()
        if not rows:
            print('No hay citas PENDIENTE mayores a 24 horas.')
            return
        print('Citas que serán canceladas (id, fecha_hora, estado, mascota_id):')
        for r in rows:
            print(r)
        # Confirm (no interactive, proceed)
        cur.execute("UPDATE citas SET estado = 'CANCELADA', motivo_cancelacion = 'Cancelada automáticamente por limpieza de pruebas' WHERE estado = 'PENDIENTE' AND fecha_hora < datetime('now', '-24 hours')")
        conn.commit()
        print('\nActualizadas filas:', cur.rowcount)
        # Show updated
        cur.execute("SELECT id, fecha_hora, estado, motivo_cancelacion FROM citas WHERE fecha_hora < datetime('now', '+1 day') ORDER BY fecha_hora LIMIT 20")
        for r in cur.fetchall():
            print(r)
    finally:
        conn.close()

if __name__ == '__main__':
    main()
