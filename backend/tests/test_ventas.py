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
