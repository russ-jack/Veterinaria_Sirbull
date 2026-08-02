import pytest
import models

@pytest.fixture
def setup_inventario(db):
    prov = models.Proveedor(ruc="20123456789", nombre="Distribuidora Vet SAC", telefono="01234567")
    prod = models.Producto(codigo="INS-001", nombre="Antipulgas", precio=25.0, stock=3, stock_minimo=5, proveedor_id=prov.id)
    db.add_all([prov, prod])
    db.commit()
    return {"proveedor_id": prov.id, "producto_id": prod.id, "proveedor": prov}

def test_proveedor_crud(client, auth_headers):
    headers = auth_headers("Administrador")
    payload = {"ruc": "20999999999", "nombre": "Laboratorio Vet Peru", "telefono": "999888777", "direccion": "Av. Lima 123", "email": "ventas@vetperu.pe"}

    resp = client.post("/api/proveedores", headers=headers, json=payload)
    assert resp.status_code == 200
    prov_id = resp.json()["id"]
    assert resp.json()["nombre"] == "Laboratorio Vet Peru"
    assert resp.json()["email"] == "ventas@vetperu.pe"

    upd = client.put(f"/api/proveedores/{prov_id}", headers=headers, json={**payload, "nombre": "Laboratorio Vet Peru SAC"})
    assert upd.status_code == 200
    assert upd.json()["nombre"] == "Laboratorio Vet Peru SAC"

    lst = client.get("/api/proveedores", headers=auth_headers("Recepcionista"))
    assert lst.status_code == 200
    assert any(p["id"] == prov_id for p in lst.json())

    dele = client.delete(f"/api/proveedores/{prov_id}", headers=headers)
    assert dele.status_code == 200
    assert client.get("/api/proveedores", headers=auth_headers("Recepcionista")).json() == []

def test_proveedor_solo_admin_crea(client, auth_headers):
    resp = client.post("/api/proveedores", headers=auth_headers("Recepcionista"), json={"ruc": "20111111111", "nombre": "No Permitido"})
    assert resp.status_code == 403

def test_ingreso_mercaderia_aumenta_stock(client, db, auth_headers, setup_inventario):
    headers = auth_headers("Administrador")
    payload = {
        "proveedor_id": setup_inventario["proveedor_id"],
        "tipo_pago": "Crédito",
        "numero_factura": "F001-00012345",
        "detalles": [
            {"producto_id": setup_inventario["producto_id"], "cantidad": 10, "precio_unitario": 20.0}
        ]
    }

    resp = client.post("/api/ingresos", headers=headers, json=payload)
    assert resp.status_code == 200
    data = resp.json()
    assert data["total"] == 200.0
    assert data["tipo_pago"] == "Crédito"
    assert data["numero_factura"] == "F001-00012345"
    assert data["proveedor_nombre"] == "Distribuidora Vet SAC"
    assert len(data["detalles"]) == 1
    assert data["detalles"][0]["producto_nombre"] == "Antipulgas"

    resp_prod = client.get("/api/productos", headers=auth_headers("Recepcionista"))
    prod = next(p for p in resp_prod.json() if p["id"] == setup_inventario["producto_id"])
    assert prod["stock"] == 13

def test_ingreso_sin_proveedor_rechazado(client, auth_headers, setup_inventario):
    headers = auth_headers("Administrador")
    payload = {
        "proveedor_id": 999,
        "tipo_pago": "Contado",
        "detalles": [{"producto_id": setup_inventario["producto_id"], "cantidad": 1, "precio_unitario": 20.0}]
    }
    resp = client.post("/api/ingresos", headers=headers, json=payload)
    assert resp.status_code == 404

def test_ingreso_cantidad_invalida(client, auth_headers, setup_inventario):
    headers = auth_headers("Administrador")
    payload = {
        "proveedor_id": setup_inventario["proveedor_id"],
        "tipo_pago": "Contado",
        "detalles": [{"producto_id": setup_inventario["producto_id"], "cantidad": 0, "precio_unitario": 20.0}]
    }
    resp = client.post("/api/ingresos", headers=headers, json=payload)
    assert resp.status_code == 400

def test_listar_ingresos(client, db, auth_headers, setup_inventario):
    headers = auth_headers("Administrador")
    client.post("/api/ingresos", headers=headers, json={
        "proveedor_id": setup_inventario["proveedor_id"],
        "tipo_pago": "Contado",
        "detalles": [{"producto_id": setup_inventario["producto_id"], "cantidad": 2, "precio_unitario": 20.0}]
    })
    resp = client.get("/api/ingresos", headers=auth_headers("Recepcionista"))
    assert resp.status_code == 200
    assert len(resp.json()) == 1

def test_editar_producto(client, auth_headers, setup_inventario):
    headers = auth_headers("Administrador")
    resp = client.put(f"/api/productos/{setup_inventario['producto_id']}", headers=headers, json={
        "codigo": "INS-001",
        "nombre": "Antipulgas Plus",
        "precio": 30.0,
        "stock": 3,
        "stock_minimo": 4,
        "proveedor_id": setup_inventario["proveedor_id"]
    })
    assert resp.status_code == 200
    assert resp.json()["nombre"] == "Antipulgas Plus"
    assert resp.json()["precio"] == 30.0
    assert resp.json()["proveedor_nombre"] == "Distribuidora Vet SAC"

def test_eliminar_ingreso_revierte_stock(client, db, auth_headers, setup_inventario):
    headers = auth_headers("Administrador")
    resp = client.post("/api/ingresos", headers=headers, json={
        "proveedor_id": setup_inventario["proveedor_id"],
        "tipo_pago": "Contado",
        "detalles": [{"producto_id": setup_inventario["producto_id"], "cantidad": 10, "precio_unitario": 20.0}]
    })
    assert resp.status_code == 200
    ingreso_id = resp.json()["id"]

    resp_prod = client.get("/api/productos", headers=auth_headers("Recepcionista"))
    prod = next(p for p in resp_prod.json() if p["id"] == setup_inventario["producto_id"])
    assert prod["stock"] == 13

    dele = client.delete(f"/api/ingresos/{ingreso_id}", headers=headers)
    assert dele.status_code == 200

    resp_prod = client.get("/api/productos", headers=auth_headers("Recepcionista"))
    prod = next(p for p in resp_prod.json() if p["id"] == setup_inventario["producto_id"])
    assert prod["stock"] == 3

    resp_ing = client.get("/api/ingresos", headers=auth_headers("Recepcionista"))
    assert all(i["id"] != ingreso_id for i in resp_ing.json())

def test_eliminar_ingreso_inexistente(client, auth_headers):
    resp = client.delete("/api/ingresos/999", headers=auth_headers("Administrador"))
    assert resp.status_code == 404

def test_eliminar_ingreso_solo_admin(client, db, auth_headers, setup_inventario):
    resp = client.post("/api/ingresos", headers=auth_headers("Administrador"), json={
        "proveedor_id": setup_inventario["proveedor_id"],
        "tipo_pago": "Contado",
        "detalles": [{"producto_id": setup_inventario["producto_id"], "cantidad": 2, "precio_unitario": 20.0}]
    })
    assert resp.status_code == 200
    ingreso_id = resp.json()["id"]
    resp = client.delete(f"/api/ingresos/{ingreso_id}", headers=auth_headers("Recepcionista"))
    assert resp.status_code == 403
