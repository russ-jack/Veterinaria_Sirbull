import pytest
import models

@pytest.fixture
def setup_inventario(db):
    prov = models.Proveedor(ruc="20123456789", razon_social="Distribuidora Vet SAC", telefono="01234567", moneda="SOL")
    prod = models.Producto(sku="INS-001", nombre="Antipulgas", precio=25.0, stock=3, stock_minimo=5, proveedor_id=prov.id)
    db.add_all([prov, prod])
    db.commit()
    return {"proveedor_id": prov.id, "producto_id": prod.id, "proveedor": prov}

def test_proveedor_crud(client, auth_headers):
    headers = auth_headers("Administrador")
    payload = {"ruc": "20999999999", "razon_social": "Laboratorio Vet Peru", "contacto": "Ana Rios", "telefono": "999888777", "direccion": "Av. Lima 123", "email": "ventas@vetperu.pe", "moneda": "USD"}

    resp = client.post("/api/proveedores", headers=headers, json=payload)
    assert resp.status_code == 200
    prov_id = resp.json()["id"]
    assert resp.json()["razon_social"] == "Laboratorio Vet Peru"
    assert resp.json()["email"] == "ventas@vetperu.pe"
    assert resp.json()["contacto"] == "Ana Rios"
    assert resp.json()["moneda"] == "USD"

    upd = client.put(f"/api/proveedores/{prov_id}", headers=headers, json={**payload, "razon_social": "Laboratorio Vet Peru SAC"})
    assert upd.status_code == 200
    assert upd.json()["razon_social"] == "Laboratorio Vet Peru SAC"

    lst = client.get("/api/proveedores", headers=auth_headers("Recepcionista"))
    assert lst.status_code == 200
    assert any(p["id"] == prov_id for p in lst.json())

    dele = client.delete(f"/api/proveedores/{prov_id}", headers=headers)
    assert dele.status_code == 200
    assert client.get("/api/proveedores", headers=auth_headers("Recepcionista")).json() == []

def test_proveedor_solo_admin_crea(client, auth_headers):
    resp = client.post("/api/proveedores", headers=auth_headers("Recepcionista"), json={"ruc": "20111111111", "razon_social": "No Permitido"})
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

def test_ingreso_guarda_costo_y_precio_venta(client, db, auth_headers, setup_inventario):
    headers = auth_headers("Administrador")
    payload = {
        "proveedor_id": setup_inventario["proveedor_id"],
        "tipo_pago": "Contado",
        "detalles": [
            {"producto_id": setup_inventario["producto_id"], "cantidad": 10, "precio_unitario": 5.0, "precio_venta": 12.0}
        ]
    }
    resp = client.post("/api/ingresos", headers=headers, json=payload)
    assert resp.status_code == 200
    assert resp.json()["detalles"][0]["precio_venta"] == 12.0

    prod = db.query(models.Producto).filter(models.Producto.id == setup_inventario["producto_id"]).first()
    assert prod.precio_compra == 5.0
    assert prod.precio == 12.0

def test_ingreso_sin_precio_venta_conserva_precio(client, db, auth_headers, setup_inventario):
    headers = auth_headers("Administrador")
    client.post("/api/ingresos", headers=headers, json={
        "proveedor_id": setup_inventario["proveedor_id"],
        "tipo_pago": "Contado",
        "detalles": [{"producto_id": setup_inventario["producto_id"], "cantidad": 4, "precio_unitario": 7.0}]
    })
    prod = db.query(models.Producto).filter(models.Producto.id == setup_inventario["producto_id"]).first()
    assert prod.precio_compra == 7.0
    assert prod.precio == 25.0

def test_ingreso_con_vencimiento_guarda_lote_y_marca_perecible(client, db, auth_headers, setup_inventario):
    headers = auth_headers("Administrador")
    payload = {
        "proveedor_id": setup_inventario["proveedor_id"],
        "tipo_pago": "Contado",
        "detalles": [
            {"producto_id": setup_inventario["producto_id"], "cantidad": 5, "precio_unitario": 20.0, "fecha_vencimiento": "2026-09-30"},
            {"producto_id": setup_inventario["producto_id"], "cantidad": 3, "precio_unitario": 18.0, "fecha_vencimiento": "2026-08-15"},
        ]
    }
    resp = client.post("/api/ingresos", headers=headers, json=payload)
    assert resp.status_code == 200
    fechas = sorted(d["fecha_vencimiento"] for d in resp.json()["detalles"])
    assert fechas == ["2026-08-15", "2026-09-30"]

    prod = db.query(models.Producto).filter(models.Producto.id == setup_inventario["producto_id"]).first()
    assert prod.es_perecible is True
    assert str(prod.fecha_vencimiento) == "2026-08-15"

def test_ingreso_vencimiento_anterior_rechazado(client, db, auth_headers, setup_inventario):
    headers = auth_headers("Administrador")
    resp = client.post("/api/ingresos", headers=headers, json={
        "proveedor_id": setup_inventario["proveedor_id"],
        "tipo_pago": "Contado",
        "detalles": [{"producto_id": setup_inventario["producto_id"], "cantidad": 2, "precio_unitario": 20.0, "fecha_vencimiento": "2020-01-01"}]
    })
    assert resp.status_code == 400

def test_ingreso_comprobante_serie_numero(client, db, auth_headers, setup_inventario):
    headers = auth_headers("Administrador")
    resp = client.post("/api/ingresos", headers=headers, json={
        "proveedor_id": setup_inventario["proveedor_id"],
        "tipo_pago": "Contado",
        "tipo_comprobante": "Boleta",
        "serie": "BA64",
        "numero": "135466",
        "detalles": [{"producto_id": setup_inventario["producto_id"], "cantidad": 2, "precio_unitario": 20.0}]
    })
    assert resp.status_code == 200
    data = resp.json()
    assert data["tipo_comprobante"] == "Boleta"
    assert data["serie"] == "BA64"
    assert data["numero"] == "135466"
    assert data["numero_factura"] == "BA64-135466"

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
        "sku": "INS-001",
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


# --- Movimientos de stock y almacenes ---

def test_ingreso_registra_movimiento(client, db, auth_headers, setup_inventario):
    headers = auth_headers("Administrador")
    client.post("/api/ingresos", headers=headers, json={
        "proveedor_id": setup_inventario["proveedor_id"],
        "tipo_pago": "Contado",
        "detalles": [{"producto_id": setup_inventario["producto_id"], "cantidad": 5, "precio_unitario": 20.0}]
    })
    mv = client.get("/api/movimientos-stock", headers=headers)
    assert mv.status_code == 200
    movs = [m for m in mv.json() if m["producto_id"] == setup_inventario["producto_id"]]
    assert movs and movs[0]["tipo_movimiento"] == "INGRESO"
    assert movs[0]["cantidad"] == 5
    assert movs[0]["referencia"] == "Ingreso #1"
    assert movs[0]["usuario_nombre"] == "admin_test"

def test_ajuste_stock_registra_movimiento(client, db, auth_headers, setup_inventario):
    headers = auth_headers("Administrador")
    resp = client.put(f"/api/productos/{setup_inventario['producto_id']}/stock", headers=headers, params={"cantidad": 4, "operacion": "sumar"})
    assert resp.status_code == 200
    mv = client.get("/api/movimientos-stock", headers=headers)
    movs = [m for m in mv.json() if m["producto_id"] == setup_inventario["producto_id"]]
    assert movs[0]["tipo_movimiento"] == "AJUSTE"
    assert movs[0]["cantidad"] == 4

def test_venta_registra_movimiento(client, db, auth_headers, setup_inventario):
    cliente = models.Cliente(dni="45556667", nombre="Cliente Mov", telefono="944455566")
    db.add(cliente)
    db.commit()
    resp = client.post("/api/ventas", headers=auth_headers("Recepcionista"), json={
        "cliente_id": cliente.id,
        "metodo_pago": "Efectivo",
        "documento_fiscal": "45556667",
        "detalles": [{"producto_id": setup_inventario["producto_id"], "cantidad": 2, "precio_unitario": 25.0}]
    })
    assert resp.status_code == 200
    venta_id = resp.json()["id"]
    mv = client.get("/api/movimientos-stock", headers=auth_headers("Recepcionista"))
    movs = [m for m in mv.json() if m["producto_id"] == setup_inventario["producto_id"]]
    assert movs[0]["tipo_movimiento"] == "VENTA"
    assert movs[0]["cantidad"] == -2
    assert movs[0]["referencia"] == f"Venta #{venta_id}"

def test_cambio_estado_almacen(client, db, auth_headers, setup_inventario):
    headers = auth_headers("Administrador")
    resp = client.put(f"/api/productos/{setup_inventario['producto_id']}/estado-almacen", headers=headers,
                      json={"estado": "Dañado", "observacion": "Botella rota"})
    assert resp.status_code == 200
    assert resp.json()["estado_almacen"] == "Dañado"
    mv = client.get("/api/movimientos-stock", headers=headers)
    movs = [m for m in mv.json() if m["producto_id"] == setup_inventario["producto_id"]]
    assert movs[0]["tipo_movimiento"] == "CAMBIO_ALMACEN"
    assert movs[0]["estado_anterior"] == "Disponible"
    assert movs[0]["estado_nuevo"] == "Dañado"

def test_cambio_estado_invalido(client, db, auth_headers, setup_inventario):
    resp = client.put(f"/api/productos/{setup_inventario['producto_id']}/estado-almacen",
                      headers=auth_headers("Administrador"), json={"estado": "Cuarentena"})
    assert resp.status_code == 400

def test_producto_no_disponible_no_se_vende(client, db, auth_headers, setup_inventario):
    cliente = models.Cliente(dni="47778889", nombre="Cliente ND", telefono="944477788")
    db.add(cliente)
    db.commit()
    client.put(f"/api/productos/{setup_inventario['producto_id']}/estado-almacen",
               headers=auth_headers("Administrador"), json={"estado": "No disponible"})
    resp = client.post("/api/ventas", headers=auth_headers("Recepcionista"), json={
        "cliente_id": cliente.id,
        "metodo_pago": "Efectivo",
        "documento_fiscal": "47778889",
        "detalles": [{"producto_id": setup_inventario["producto_id"], "cantidad": 1, "precio_unitario": 25.0}]
    })
    assert resp.status_code == 400
    assert "no disponible" in resp.json()["detail"].lower() or "estado" in resp.json()["detail"].lower()

def test_movimientos_requiere_rol_inventario(client, db, auth_headers, setup_inventario):
    resp = client.get("/api/movimientos-stock", headers=auth_headers("Veterinario"))
    assert resp.status_code == 403


# --- Movimiento parcial entre almacenes (cantidad) ---

def test_mover_stock_parcial_entre_almacenes(client, db, auth_headers, setup_inventario):
    headers = auth_headers("Administrador")
    pid = setup_inventario["producto_id"]
    resp = client.post("/api/almacenes/mover", headers=headers, json={
        "producto_id": pid,
        "cantidad": 2,
        "almacen_origen": "Disponible",
        "almacen_destino": "Dañado",
        "observacion": "Caja golpeada",
    })
    assert resp.status_code == 200
    data = resp.json()
    assert data["stock"] == 3
    por_almacen = {s["almacen"]: s["cantidad"] for s in data["stock_por_almacen"]}
    assert por_almacen.get("Disponible") == 1
    assert por_almacen.get("Dañado") == 2
    assert data["estado_almacen"] == "Disponible"

    mv = client.get("/api/movimientos-stock", headers=headers)
    movs = [m for m in mv.json() if m["producto_id"] == pid]
    assert movs[0]["tipo_movimiento"] == "CAMBIO_ALMACEN"
    assert movs[0]["cantidad"] == 2
    assert movs[0]["estado_anterior"] == "Disponible"
    assert movs[0]["estado_nuevo"] == "Dañado"

def test_mover_todo_stock_cambia_estado_producto(client, db, auth_headers, setup_inventario):
    headers = auth_headers("Administrador")
    pid = setup_inventario["producto_id"]
    resp = client.post("/api/almacenes/mover", headers=headers, json={
        "producto_id": pid,
        "cantidad": 3,
        "almacen_origen": "Disponible",
        "almacen_destino": "Vencido",
        "observacion": "Producto vencido",
    })
    assert resp.status_code == 200
    data = resp.json()
    assert data["stock"] == 3
    assert data["estado_almacen"] == "Vencido"
    por_almacen = {s["almacen"]: s["cantidad"] for s in data["stock_por_almacen"]}
    assert por_almacen.get("Disponible", 0) == 0
    assert por_almacen.get("Vencido") == 3

def test_mover_stock_cantidad_insuficiente(client, db, auth_headers, setup_inventario):
    resp = client.post("/api/almacenes/mover", headers=auth_headers("Administrador"), json={
        "producto_id": setup_inventario["producto_id"],
        "cantidad": 10,
        "almacen_origen": "Disponible",
        "almacen_destino": "Dañado",
    })
    assert resp.status_code == 400
    assert "Stock insuficiente" in resp.json()["detail"]

def test_mover_stock_mismos_almacenes(client, db, auth_headers, setup_inventario):
    resp = client.post("/api/almacenes/mover", headers=auth_headers("Administrador"), json={
        "producto_id": setup_inventario["producto_id"],
        "cantidad": 1,
        "almacen_origen": "Disponible",
        "almacen_destino": "Disponible",
    })
    assert resp.status_code == 400

def test_mover_stock_cantidad_invalida(client, db, auth_headers, setup_inventario):
    resp = client.post("/api/almacenes/mover", headers=auth_headers("Administrador"), json={
        "producto_id": setup_inventario["producto_id"],
        "cantidad": 0,
        "almacen_origen": "Disponible",
        "almacen_destino": "Dañado",
    })
    assert resp.status_code == 400

def test_mover_stock_producto_inexistente(client, db, auth_headers):
    resp = client.post("/api/almacenes/mover", headers=auth_headers("Administrador"), json={
        "producto_id": 999,
        "cantidad": 1,
        "almacen_origen": "Disponible",
        "almacen_destino": "Dañado",
    })
    assert resp.status_code == 404


# --- SKU automático y catálogo (categorías, familias, marcas) ---

def test_next_sku_secuencia_20260001(client, db, auth_headers, setup_inventario):
    headers = auth_headers("Administrador")
    resp = client.get("/api/productos/next-sku", headers=headers)
    assert resp.status_code == 200
    assert resp.json()["sku"] == "20260001"

def test_crear_producto_skus_ascendentes(client, db, auth_headers):
    headers = auth_headers("Administrador")
    r1 = client.post("/api/productos", headers=headers, json={
        "sku": "", "nombre": "Prod A", "precio": 10.0, "stock": 5, "stock_minimo": 2
    })
    assert r1.status_code == 200
    assert r1.json()["sku"] == "20260001"

    r2 = client.post("/api/productos", headers=headers, json={
        "sku": "", "nombre": "Prod B", "precio": 12.0, "stock": 5, "stock_minimo": 2
    })
    assert r2.status_code == 200
    assert r2.json()["sku"] == "20260002"

    next_sku = client.get("/api/productos/next-sku", headers=headers).json()["sku"]
    assert next_sku == "20260003"

def test_sku_duplicado_rechazado(client, db, auth_headers):
    headers = auth_headers("Administrador")
    payload = {"sku": "20260001", "nombre": "Prod", "precio": 10.0, "stock": 1, "stock_minimo": 1}
    assert client.post("/api/productos", headers=headers, json=payload).status_code == 200
    resp = client.post("/api/productos", headers=headers, json=payload)
    assert resp.status_code == 409

def test_categoria_familia_marca_crud(client, db, auth_headers):
    headers = auth_headers("Administrador")
    cat = client.post("/api/categorias", headers=headers, json={"nombre": "Alimentos"})
    assert cat.status_code == 200
    cat_id = cat.json()["id"]

    dup = client.post("/api/categorias", headers=headers, json={"nombre": "Alimentos"})
    assert dup.status_code == 409

    fam = client.post("/api/familias", headers=headers, json={"nombre": "Perros"})
    assert fam.status_code == 200

    mar = client.post("/api/marcas", headers=headers, json={"nombre": "Royal Canin"})
    assert mar.status_code == 200

    lst = client.get("/api/categorias", headers=auth_headers("Recepcionista"))
    assert lst.status_code == 200
    assert any(c["id"] == cat_id for c in lst.json())

    upd = client.put(f"/api/categorias/{cat_id}", headers=headers, json={"nombre": "Alimentos Premium"})
    assert upd.status_code == 200
    assert upd.json()["nombre"] == "Alimentos Premium"

    vet = client.post("/api/categorias", headers=auth_headers("Veterinario"), json={"nombre": "X"})
    assert vet.status_code == 403

    dele = client.delete(f"/api/categorias/{cat_id}", headers=headers)
    assert dele.status_code == 200

def test_producto_con_categoria_familia_marca(client, db, auth_headers):
    headers = auth_headers("Administrador")
    cat = client.post("/api/categorias", headers=headers, json={"nombre": "Alimentos"}).json()
    fam = client.post("/api/familias", headers=headers, json={"nombre": "Perros"}).json()
    mar = client.post("/api/marcas", headers=headers, json={"nombre": "Royal Canin"}).json()

    resp = client.post("/api/productos", headers=headers, json={
        "sku": "", "nombre": "Alimento Royal 12kg", "precio": 210.0, "stock": 5, "stock_minimo": 2,
        "categoria_id": cat["id"], "familia_id": fam["id"], "marca_id": mar["id"]
    })
    assert resp.status_code == 200
    data = resp.json()
    assert data["categoria_nombre"] == "Alimentos"
    assert data["familia_nombre"] == "Perros"
    assert data["marca_nombre"] == "Royal Canin"
