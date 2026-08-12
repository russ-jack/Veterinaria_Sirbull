import sqlite3
conn = sqlite3.connect('veterinaria.db')
c = conn.cursor()

# Check configuracion
c.execute('SELECT * FROM configuracion')
print("CONFIGURACION:")
for row in c.fetchall():
    print(row)

# Check some sample data
c.execute('SELECT * FROM clientes LIMIT 3')
print("\nCLIENTES:")
for row in c.fetchall():
    print(row)

c.execute('SELECT * FROM mascotas LIMIT 5')
print("\nMASCOTAS:")
for row in c.fetchall():
    print(row)

c.execute('SELECT * FROM citas LIMIT 5')
print("\nCITAS:")
for row in c.fetchall():
    print(row)

c.execute('SELECT * FROM pagos LIMIT 5')
print("\nPAGOS:")
for row in c.fetchall():
    print(row)

c.execute('SELECT * FROM ventas LIMIT 3')
print("\nVENTAS:")
for row in c.fetchall():
    print(row)

c.execute('SELECT * FROM examenes_auxiliares')
print("\nEXAMENES AUXILIARES:")
for row in c.fetchall():
    print(row)