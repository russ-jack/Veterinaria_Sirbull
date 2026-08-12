import pytest
import models
from auth import create_access_token
from datetime import timedelta

@pytest.fixture
def setup_ventas_data(db):
    cliente = models.Cliente(dni="111222333", nombre="Cliente Venta", telefono="555111222")
    producto_ok = models.Producto(sku="PROD-OK", nombre="Prod OK", precio=10.0, stock=20)
    producto_no_stock = models.Producto(sku="PROD-NO", nombre="Prod NO", precio=5.0, stock=1)
    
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

def test_create_venta_boleta_acepta_carnet_extranjeria(client, auth_headers, setup_ventas_data):
    headers = auth_headers("Recepcionista")
    payload = {
        "cliente_id": setup_ventas_data["cliente_id"],
        "metodo_pago": "Efectivo",
        "tipo_comprobante": "Boleta",
        "documento_fiscal": "200123456789",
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

def test_create_venta_producto_vencido_rechazado(client, auth_headers, setup_ventas_data, db):
    import datetime
    headers = auth_headers("Recepcionista")
    vencido = models.Producto(sku="PROD-VEN", nombre="Medicamento Vencido", precio=8.0, stock=5,
                              fecha_vencimiento=datetime.date(2020, 1, 1))
    db.add(vencido)
    db.commit()
    payload = {
        "cliente_id": setup_ventas_data["cliente_id"],
        "metodo_pago": "Efectivo",
        "documento_fiscal": "12345678",
        "detalles": [
            {
                "producto_id": vencido.id,
                "cantidad": 1,
                "precio_unitario": 8.0
            }
        ]
    }
    response = client.post("/api/ventas", headers=headers, json=payload)
    assert response.status_code == 400
    assert "vencido" in response.json()["detail"]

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

def _crear_venta(client, headers, setup_ventas_data, cantidad=1):
    payload = {
        "cliente_id": setup_ventas_data["cliente_id"],
        "metodo_pago": "Efectivo",
        "tipo_comprobante": "Boleta",
        "documento_fiscal": "12345678",
        "detalles": [
            {
                "producto_id": setup_ventas_data["prod_ok_id"],
                "cantidad": cantidad,
                "precio_unitario": 10.0
            }
        ]
    }
    resp = client.post("/api/ventas", headers=headers, json=payload)
    assert resp.status_code == 200
    return resp.json()

def _entregar_venta(client, headers, venta_id):
    resp = client.put(f"/api/ventas/{venta_id}/estado", headers=headers, params={"estado": "Confirmada"})
    assert resp.status_code == 200
    resp = client.put(f"/api/ventas/{venta_id}/estado", headers=headers, params={"estado": "Entregada"})
    assert resp.status_code == 200

def test_venta_comprobante_correlativo(client, auth_headers, setup_ventas_data):
    headers = auth_headers("Recepcionista")
    v1 = _crear_venta(client, headers, setup_ventas_data)
    v2 = _crear_venta(client, headers, setup_ventas_data)
    assert v1["serie"] == "BA64"
    assert v1["numero"] == "0000000001"
    assert v1["comprobante"] == "BA64-0000000001"
    assert v2["numero"] == "0000000002"

def test_cancelar_venta_revierte_stock(client, auth_headers, setup_ventas_data):
    headers = auth_headers("Recepcionista")
    venta = _crear_venta(client, headers, setup_ventas_data, cantidad=3)

    resp = client.put(f"/api/ventas/{venta['id']}/estado", headers=headers, params={"estado": "Cancelada"})
    assert resp.status_code == 200
    assert resp.json()["estado"] == "Cancelada"

    productos = client.get("/api/productos", headers=headers).json()
    prod_ok = next(p for p in productos if p["id"] == setup_ventas_data["prod_ok_id"])
    assert prod_ok["stock"] == 20

def test_transicion_estado_invalida(client, auth_headers, setup_ventas_data):
    headers = auth_headers("Administrador")
    venta = _crear_venta(client, headers, setup_ventas_data)
    resp = client.put(f"/api/ventas/{venta['id']}/estado", headers=headers, params={"estado": "Entregada"})
    assert resp.status_code == 400
    assert "No se puede pasar" in resp.json()["detail"]

def test_solicitar_anulacion_cliente_y_aprobacion_admin(client, db, auth_headers, setup_ventas_data):
    user = models.Usuario(username="cliente_anul", hashed_password="x", rol=models.RolEnum.CLIENTE)
    db.add(user)
    db.commit()
    cliente = models.Cliente(dni="666555444", nombre="Cliente Anulacion", telefono="555666777", usuario_id=user.id)
    db.add(cliente)
    db.commit()
    token = create_access_token(data={"sub": "cliente_anul", "rol": "Cliente"}, expires_delta=timedelta(minutes=30))
    headers = {"Authorization": f"Bearer {token}"}
    admin_headers = auth_headers("Administrador")

    payload = {
        "metodo_pago": "Tarjeta",
        "tipo_comprobante": "Boleta",
        "documento_fiscal": "12345678",
        "detalles": [
            {"producto_id": setup_ventas_data["prod_ok_id"], "cantidad": 2, "precio_unitario": 10.0}
        ]
    }
    crear = client.post("/api/ventas", headers=headers, json=payload)
    assert crear.status_code == 200
    venta_id = crear.json()["id"]

    resp = client.post(f"/api/ventas/{venta_id}/solicitar-anulacion", headers=headers)
    assert resp.status_code == 200
    assert resp.json()["estado"] == "Anulación solicitada"

    # Admin aprueba la anulación → cancelada y stock revertido
    aprobar = client.put(f"/api/ventas/{venta_id}/estado", headers=admin_headers, params={"estado": "Cancelada"})
    assert aprobar.status_code == 200
    assert aprobar.json()["estado"] == "Cancelada"

    productos = client.get("/api/productos", headers=admin_headers).json()
    prod_ok = next(p for p in productos if p["id"] == setup_ventas_data["prod_ok_id"])
    assert prod_ok["stock"] == 20

    # Cliente ya no puede solicitar de nuevo (estado final)
    resp2 = client.post(f"/api/ventas/{venta_id}/solicitar-anulacion", headers=headers)
    assert resp2.status_code == 400

def test_solicitar_anulacion_cliente_ajeno_rechazada(client, db, auth_headers, setup_ventas_data):
    user = models.Usuario(username="cliente_anul2", hashed_password="x", rol=models.RolEnum.CLIENTE)
    db.add(user)
    db.commit()
    cliente = models.Cliente(dni="555444333", nombre="Cliente Anulacion 2", telefono="555444333", usuario_id=user.id)
    db.add(cliente)
    db.commit()
    token = create_access_token(data={"sub": "cliente_anul2", "rol": "Cliente"}, expires_delta=timedelta(minutes=30))
    headers = {"Authorization": f"Bearer {token}"}

    recep = auth_headers("Recepcionista")
    venta = _crear_venta(client, recep, setup_ventas_data)

    resp = client.post(f"/api/ventas/{venta['id']}/solicitar-anulacion", headers=headers)
    assert resp.status_code == 403

def test_devolver_venta_extorno(client, auth_headers, setup_ventas_data):
    headers = auth_headers("Administrador")
    venta = _crear_venta(client, headers, setup_ventas_data, cantidad=2)
    _entregar_venta(client, headers, venta["id"])

    resp = client.post(f"/api/ventas/{venta['id']}/devolver", headers=headers,
                       json={"tipo": "EXTORNO", "motivo": "Cliente no conforme"})
    assert resp.status_code == 200

    devoluciones = client.get("/api/devoluciones", headers=headers).json()
    assert len(devoluciones) == 1
    assert devoluciones[0]["tipo"] == "EXTORNO"
    assert devoluciones[0]["venta_id"] == venta["id"]

    productos = client.get("/api/productos", headers=headers).json()
    prod_ok = next(p for p in productos if p["id"] == setup_ventas_data["prod_ok_id"])
    assert prod_ok["stock"] == 20

def test_devolver_nota_credito(client, auth_headers, setup_ventas_data):
    headers = auth_headers("Administrador")
    venta = _crear_venta(client, headers, setup_ventas_data, cantidad=2)
    _entregar_venta(client, headers, venta["id"])

    resp = client.post(f"/api/ventas/{venta['id']}/devolver", headers=headers,
                       json={"tipo": "NOTA_CREDITO", "motivo": "Devolución a nota"})
    assert resp.status_code == 200

    notas = client.get("/api/notas-credito", headers=headers).json()
    assert len(notas) == 1
    assert notas[0]["codigo"].startswith("NC-")
    assert notas[0]["monto"] == 20.0
    assert notas[0]["saldo"] == 20.0
    assert notas[0]["estado"] == "ACTIVA"

def test_devolver_venta_no_entregada_rechazada(client, auth_headers, setup_ventas_data):
    headers = auth_headers("Administrador")
    venta = _crear_venta(client, headers, setup_ventas_data)
    resp = client.post(f"/api/ventas/{venta['id']}/devolver", headers=headers,
                       json={"tipo": "EXTORNO"})
    assert resp.status_code == 400
    assert "entregadas" in resp.json()["detail"]

def test_venta_detalle_acceso_cliente(client, db, setup_ventas_data):
    user = models.Usuario(username="cliente_detalle", hashed_password="x", rol=models.RolEnum.CLIENTE)
    db.add(user)
    db.commit()
    cliente = models.Cliente(dni="444333222", nombre="Cliente Detalle", telefono="555333444", usuario_id=user.id)
    db.add(cliente)
    db.commit()
    token = create_access_token(data={"sub": "cliente_detalle", "rol": "Cliente"}, expires_delta=timedelta(minutes=30))
    headers = {"Authorization": f"Bearer {token}"}

    payload = {
        "metodo_pago": "Efectivo",
        "tipo_comprobante": "Boleta",
        "documento_fiscal": "12345678",
        "detalles": [
            {"producto_id": setup_ventas_data["prod_ok_id"], "cantidad": 1, "precio_unitario": 10.0}
        ]
    }
    crear = client.post("/api/ventas", headers=headers, json=payload)
    assert crear.status_code == 200
    venta_id = crear.json()["id"]

    resp = client.get(f"/api/ventas/{venta_id}", headers=headers)
    assert resp.status_code == 200
    assert resp.json()["id"] == venta_id

    # Otro cliente no debe acceder
    user2 = models.Usuario(username="cliente_detalle2", hashed_password="x", rol=models.RolEnum.CLIENTE)
    db.add(user2)
    db.commit()
    cliente2 = models.Cliente(dni="333222111", nombre="Otro Detalle", telefono="555222333", usuario_id=user2.id)
    db.add(cliente2)
    db.commit()
    token2 = create_access_token(data={"sub": "cliente_detalle2", "rol": "Cliente"}, expires_delta=timedelta(minutes=30))
    resp2 = client.get(f"/api/ventas/{venta_id}", headers={"Authorization": f"Bearer {token2}"})
    assert resp2.status_code == 403
