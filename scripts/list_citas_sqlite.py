import sqlite3, os, json

if __name__ == '__main__':
    db_path = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'veterinaria.db'))
    if not os.path.exists(db_path):
        print('DB file not found:', db_path)
        raise SystemExit(1)
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    try:
        cur.execute("SELECT id, fecha_hora, estado, mascota_id FROM citas WHERE fecha_hora >= datetime('now') AND fecha_hora <= datetime('now', '+7 days') ORDER BY fecha_hora")
        rows = cur.fetchall()
        out = []
        for r in rows:
            out.append({'id': r[0], 'fecha_hora': r[1], 'estado': r[2], 'mascota_id': r[3]})
        print(json.dumps(out, indent=2, ensure_ascii=False))
    finally:
        conn.close()
