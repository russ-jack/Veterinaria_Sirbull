import pytest

def test_crud_cliente(client, auth_headers):
    headers = auth_headers("Recepcionista")
    
    # Create
    payload = {"dni": "000111222", "nombre": "Test Client", "telefono": "123456789"}
    resp = client.post("/api/clientes", headers=headers, json=payload)
    assert resp.status_code == 200
    assert resp.json()["dni"] == "000111222"
    cliente_id = resp.json()["id"]
    
    # Read
    resp_get = client.get("/api/clientes", headers=headers)
    assert resp_get.status_code == 200
    assert any(c["dni"] == "000111222" for c in resp_get.json())
    
    # Create Mascota
    masc_payload = {"nombre": "Fido", "especie": "Perro"}
    resp_masc = client.post(f"/api/clientes/{cliente_id}/mascotas", headers=headers, json=masc_payload)
    assert resp_masc.status_code == 200
    assert resp_masc.json()["nombre"] == "Fido"

def test_crud_producto(client, auth_headers):
    headers = auth_headers("Administrador")
    
    # Create
    payload = {"codigo": "VAC-001", "nombre": "Vacuna Antirrábica", "precio": 15.0, "stock": 50, "stock_minimo": 10}
    resp = client.post("/api/productos", headers=headers, json=payload)
    assert resp.status_code == 200
    prod_id = resp.json()["id"]
    
    # Update stock
    resp_stock = client.put(f"/api/productos/{prod_id}/stock?cantidad=10&operacion=sumar", headers=headers)
    assert resp_stock.status_code == 200
    assert resp_stock.json()["stock"] == 60

def test_crud_citas(client, auth_headers, db):
    import models
    from datetime import datetime, timedelta
    
    # Manually insert a client and mascota for cita
    cliente = models.Cliente(dni="cita123", nombre="Dueño Cita", telefono="cita123")
    db.add(cliente)
    db.commit()
    mascota = models.Mascota(nombre="Cita Pet", especie="Gato", cliente_id=cliente.id)
    db.add(mascota)
    db.commit()
    
    headers = auth_headers("Recepcionista")
    fecha = (datetime.now() + timedelta(days=1)).isoformat()
    payload = {
        "fecha_hora": fecha,
        "motivo": "Consulta general",
        "mascota_id": mascota.id
    }
    
    resp = client.post("/api/citas", headers=headers, json=payload)
    assert resp.status_code == 200
    cita_id = resp.json()["id"]
    
    resp_estado = client.put(f"/api/citas/{cita_id}/estado?estado=Completada", headers=headers)
    assert resp_estado.status_code == 200
    assert resp_estado.json()["estado"] == "Completada"
