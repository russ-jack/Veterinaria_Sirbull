import sqlite3, os, json

DB_PATH = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'veterinaria.db'))

if __name__ == '__main__':
    if not os.path.exists(DB_PATH):
        print('DB not found:', DB_PATH)
        raise SystemExit(1)
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    try:
        print('Clientes:')
        cur.execute('SELECT id, nombre, telefono, foto_url, usuario_id FROM clientes')
        for r in cur.fetchall():
            print({'id': r[0], 'nombre': r[1], 'telefono': r[2], 'foto_url': bool(r[3]), 'usuario_id': r[4]})
        print('\nMascotas:')
        cur.execute('SELECT id, nombre, cliente_id, foto_url FROM mascotas')
        for r in cur.fetchall():
            print({'id': r[0], 'nombre': r[1], 'cliente_id': r[2], 'foto_url': bool(r[3])})
    finally:
        conn.close()
