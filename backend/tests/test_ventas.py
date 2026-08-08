import pytest
import models
from auth import create_access_token
from datetime import timedelta

@pytest.fixture
def setup_ventas_data(db):
    cliente = models.Cliente(dni="111222333", nombre="Cliente Venta", telefono="555111222")
    producto_ok = models.Producto(codigo="PROD-OK", nombre="Prod OK", precio=10.0, stock=20)
    producto_no_stock = models.Producto(codigo="PROD-NO", nombre="Prod NO", precio=5.0, stock=1)
    
    db.add_all([cliente, producto_ok, producto_no_stock])
    db.commit()
    return {
        "cliente_id": cliente.id,
        "prod_ok_id": producto_ok.id,
        "prod_no_stock_id": producto_no_stock.id
    }

def test_create_venta_success(client, auth_headers, setup_ventas_data):
    headers = auth_headers("Recepcionista")
    payload = {
        "cliente_id": setup_ventas_data["cliente_id"],
        "metodo_pago": "Efectivo",
        "documento_fiscal": "12345678",
        "detalles": [
            {
                "producto_id": setup_ventas_data["prod_ok_id"],
                "cantidad": 5,
                "precio_unitario": 10.0
            }
        ]
    }
    
    response = client.post("/api/ventas", headers=headers, json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 50.0
    assert len(data["detalles"]) == 1
    
    # Check if stock was reduced
    resp_prod = client.get("/api/productos", headers=headers)
    productos = resp_prod.json()
    prod_ok = next(p for p in productos if p["id"] == setup_ventas_data["prod_ok_id"])
    assert prod_ok["stock"] == 15

def test_create_venta_insufficient_stock(client, auth_headers, setup_ventas_data):
    headers = auth_headers("Administrador")
    payload = {
        "cliente_id": setup_ventas_data["cliente_id"],
        "metodo_pago": "Tarjeta",
        "documento_fiscal": "12345678",
        "detalles": [
            {
                "producto_id": setup_ventas_data["prod_no_stock_id"],
                "cantidad": 5,
                "precio_unitario": 5.0
            }
        ]
    }
    
    response = client.post("/api/ventas", headers=headers, json=payload)
    assert response.status_code == 400
    assert "Stock insuficiente" in response.json()["detail"]

def test_tienda_checkout_cliente_sin_cliente_id(client, db, setup_ventas_data):
    user = models.Usuario(username="cliente_tienda", hashed_password="x", rol=models.RolEnum.CLIENTE)
    db.add(user)
    db.commit()
    cliente = models.Cliente(dni="999000111", nombre="Cliente Tienda", telefono="555000999", usuario_id=user.id)
    db.add(cliente)
    db.commit()

    token = create_access_token(data={"sub": "cliente_tienda", "rol": "Cliente"}, expires_delta=timedelta(minutes=30))
    headers = {"Authorization": f"Bearer {token}"}
    payload = {
        "metodo_pago": "Tarjeta",
        "documento_fiscal": "12345678",
        "detalles": [
            {
                "producto_id": setup_ventas_data["prod_ok_id"],
                "cantidad": 2,
                "precio_unitario": 10.0
            }
        ]
    }
    
    response = client.post("/api/ventas", headers=headers, json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 20.0
    assert data["cliente_id"] == cliente.id

def test_create_venta_genera_codigo_recojo_y_estado_pendiente(client, auth_headers, setup_ventas_data):
    headers = auth_headers("Recepcionista")
    payload = {
        "cliente_id": setup_ventas_data["cliente_id"],
        "metodo_pago": "Efectivo",
        "tipo_comprobante": "Factura",
        "documento_fiscal": "20123456789",
        "detalles": [
            {
                "producto_id": setup_ventas_data["prod_ok_id"],
                "cantidad": 1,
                "precio_unitario": 10.0
            }
        ]
    }

    response = client.post("/api/ventas", headers=headers, json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["tipo_comprobante"] == "Factura"
    assert data["estado"] == "Pendiente"
    assert data["codigo_recojo"] and data["codigo_recojo"].startswith("SRB-")

def test_create_venta_tipo_comprobante_invalido(client, auth_headers, setup_ventas_data):
    headers = auth_headers("Recepcionista")
    payload = {
        "cliente_id": setup_ventas_data["cliente_id"],
        "metodo_pago": "Efectivo",
        "tipo_comprobante": "Nota de Credito",
        "detalles": [
            {
                "producto_id": setup_ventas_data["prod_ok_id"],
                "cantidad": 1,
                "precio_unitario": 10.0
            }
        ]
    }

    response = client.post("/api/ventas", headers=headers, json=payload)
    assert response.status_code == 400

def test_create_venta_requiere_documento(client, auth_headers, setup_ventas_data):
    headers = auth_headers("Recepcionista")
    payload = {
        "cliente_id": setup_ventas_data["cliente_id"],
        "metodo_pago": "Efectivo",
        "tipo_comprobante": "Boleta",
        "detalles": [
            {
                "producto_id": setup_ventas_data["prod_ok_id"],
                "cantidad": 1,
                "precio_unitario": 10.0
            }
        ]
    }
    response = client.post("/api/ventas", headers=headers, json=payload)
    assert response.status_code == 400
    assert "DNI" in response.json()["detail"]

def test_create_venta_dni_invalido(client, auth_headers, setup_ventas_data):
    headers = auth_headers("Recepcionista")
    payload = {
        "cliente_id": setup_ventas_data["cliente_id"],
        "metodo_pago": "Efectivo",
        "tipo_comprobante": "Boleta",
        "documento_fiscal": "123",
        "detalles": [
            {
                "producto_id": setup_ventas_data["prod_ok_id"],
                "cantidad": 1,
                "precio_unitario": 10.0
            }
        ]
    }
    response = client.post("/api/ventas", headers=headers, json=payload)
    assert response.status_code == 400
    assert "DNI" in response.json()["detail"]

def test_create_venta_factura_requiere_ruc(client, auth_headers, setup_ventas_data):
    headers = auth_headers("Recepcionista")
    payload = {
        "cliente_id": setup_ventas_data["cliente_id"],
        "metodo_pago": "Efectivo",
        "tipo_comprobante": "Factura",
        "documento_fiscal": "12345678",
        "detalles": [
            {
                "producto_id": setup_ventas_data["prod_ok_id"],
                "cantidad": 1,
                "precio_unitario": 10.0
            }
        ]
    }
    response = client.post("/api/ventas", headers=headers, json=payload)
    assert response.status_code == 400
    assert "RUC" in response.json()["detail"]

def test_cambio_estado_venta(client, auth_headers, setup_ventas_data):
    headers = auth_headers("Recepcionista")
    payload = {
        "cliente_id": setup_ventas_data["cliente_id"],
        "metodo_pago": "Efectivo",
        "documento_fiscal": "12345678",
        "detalles": [
            {
                "producto_id": setup_ventas_data["prod_ok_id"],
                "cantidad": 1,
                "precio_unitario": 10.0
            }
        ]
    }
    create_resp = client.post("/api/ventas", headers=headers, json=payload)
    assert create_resp.status_code == 200
    venta_id = create_resp.json()["id"]

    resp = client.put(f"/api/ventas/{venta_id}/estado", headers=headers, params={"estado": "Confirmada"})
    assert resp.status_code == 200
    assert resp.json()["estado"] == "Confirmada"

    resp = client.put(f"/api/ventas/{venta_id}/estado", headers=headers, params={"estado": "Entregada"})
    assert resp.status_code == 200
    assert resp.json()["estado"] == "Entregada"

def test_cambio_estado_invalido(client, auth_headers, setup_ventas_data):
    headers = auth_headers("Administrador")
    payload = {
        "cliente_id": setup_ventas_data["cliente_id"],
        "metodo_pago": "Efectivo",
        "documento_fiscal": "12345678",
        "detalles": [
            {
                "producto_id": setup_ventas_data["prod_ok_id"],
                "cantidad": 1,
                "precio_unitario": 10.0
            }
        ]
    }
    create_resp = client.post("/api/ventas", headers=headers, json=payload)
    venta_id = create_resp.json()["id"]

    resp = client.put(f"/api/ventas/{venta_id}/estado", headers=headers, params={"estado": "Inexistente"})
    assert resp.status_code == 400

def test_ventas_mias_cliente(client, db, setup_ventas_data):
    user = models.Usuario(username="cliente_compras", hashed_password="x", rol=models.RolEnum.CLIENTE)
    db.add(user)
    db.commit()
    cliente = models.Cliente(dni="888777666", nombre="Cliente Compras", telefono="555888999", usuario_id=user.id)
    db.add(cliente)
    db.commit()

    token = create_access_token(data={"sub": "cliente_compras", "rol": "Cliente"}, expires_delta=timedelta(minutes=30))
    headers = {"Authorization": f"Bearer {token}"}

    payload = {
        "metodo_pago": "Tarjeta",
        "tipo_comprobante": "Boleta",
        "documento_fiscal": "12345678",
        "detalles": [
            {
                "producto_id": setup_ventas_data["prod_ok_id"],
                "cantidad": 2,
                "precio_unitario": 10.0
            }
        ]
    }
    create_resp = client.post("/api/ventas", headers=headers, json=payload)
    assert create_resp.status_code == 200

    resp = client.get("/api/ventas/mias", headers=headers)
    assert resp.status_code == 200
    data = resp.json()
    assert len(data) == 1
    assert data[0]["codigo_recojo"].startswith("SRB-")
    assert data[0]["estado"] == "Pendiente"

    # Un cliente no debe ver ventas de otro
    user2 = models.Usuario(username="cliente_compras2", hashed_password="x", rol=models.RolEnum.CLIENTE)
    db.add(user2)
    db.commit()
    cliente2 = models.Cliente(dni="777666555", nombre="Otro Cliente", telefono="555777888", usuario_id=user2.id)
    db.add(cliente2)
    db.commit()
    token2 = create_access_token(data={"sub": "cliente_compras2", "rol": "Cliente"}, expires_delta=timedelta(minutes=30))
    resp2 = client.get("/api/ventas/mias", headers={"Authorization": f"Bearer {token2}"})
    assert resp2.status_code == 200
    assert resp2.json() == []
