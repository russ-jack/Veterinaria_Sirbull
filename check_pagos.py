import sqlite3
conn = sqlite3.connect('veterinaria.db')
c = conn.cursor()
c.execute('PRAGMA table_info(pagos)')
print("PAGOS COLUMNS:")
for row in c.fetchall():
    print(row)