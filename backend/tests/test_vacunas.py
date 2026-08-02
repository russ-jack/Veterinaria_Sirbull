import pytest
import models
from datetime import date, timedelta

@pytest.fixture
def setup_vacuna_data(db):
    cliente = models.Cliente(dni="999888777", nombre="Cliente Vacuna", telefono="555222333")
    db.add(cliente)
    db.commit()
    mascota = models.Mascota(nombre="Rocky", especie="Perro", cliente_id=cliente.id)
    db.add(mascota)
    db.commit()
    producto = models.Producto(codigo="VAC-A", nombre="Vacuna Antirrabica", precio=15.0, stock=10)
    producto_sin_stock = models.Producto(codigo="VAC-B", nombre="Vacuna Sin Stock", precio=15.0, stock=0)
    db.add_all([producto, producto_sin_stock])
    db.commit()
    return {
        "cliente_id": cliente.id,
        "mascota_id": mascota.id,
        "producto_id": producto.id,
        "producto_sin_stock_id": producto_sin_stock.id,
    }

def test_create_vacuna_con_producto_descuenta_stock_y_calcula_proxima(client, auth_headers, setup_vacuna_data):
    headers = auth_headers("Administrador")
    payload = {
        "producto_id": setup_vacuna_data["producto_id"],
        "fecha_aplicacion": date.today().isoformat(),
        "intervalo_dias": 365,
    }

    response = client.post(
        f"/api/mascotas/{setup_vacuna_data['mascota_id']}/vacunas",
        headers=headers,
        json=payload,
    )
    assert response.status_code == 200
    data = response.json()
    assert data["tipo"] == "Vacuna Antirrabica"
    assert data["producto_nombre"] == "Vacuna Antirrabica"
    assert data["intervalo_dias"] == 365
    assert data["proxima_dosis"] == (date.today() + timedelta(days=365)).isoformat()

    # Stock descontado de 10 a 9
    resp_prod = client.get("/api/productos", headers=headers)
    prod = next(p for p in resp_prod.json() if p["id"] == setup_vacuna_data["producto_id"])
    assert prod["stock"] == 9

    # La vacuna aparece en el historial
    hist = client.get(f"/api/mascotas/{setup_vacuna_data['mascota_id']}/historial", headers=headers)
    assert hist.status_code == 200
    assert len(hist.json()["vacunas"]) == 1

def test_create_vacuna_sin_stock_rechazada(client, auth_headers, setup_vacuna_data):
    headers = auth_headers("Veterinario")
    payload = {
        "producto_id": setup_vacuna_data["producto_sin_stock_id"],
        "fecha_aplicacion": date.today().isoformat(),
        "intervalo_dias": 365,
    }

    response = client.post(
        f"/api/mascotas/{setup_vacuna_data['mascota_id']}/vacunas",
        headers=headers,
        json=payload,
    )
    assert response.status_code == 400
    assert "Stock insuficiente" in response.json()["detail"]

def test_get_clientes_serializa_vacunas(client, auth_headers, setup_vacuna_data):
    headers = auth_headers("Administrador")
    client.post(
        f"/api/mascotas/{setup_vacuna_data['mascota_id']}/vacunas",
        headers=headers,
        json={
            "producto_id": setup_vacuna_data["producto_id"],
            "fecha_aplicacion": date.today().isoformat(),
            "intervalo_dias": 365,
        },
    )

    resp = client.get("/api/clientes", headers=headers)
    assert resp.status_code == 200
    cliente = next(c for c in resp.json() if c["id"] == setup_vacuna_data["cliente_id"])
    mascota = next(m for m in cliente["mascotas"] if m["id"] == setup_vacuna_data["mascota_id"])
    assert len(mascota["vacunas"]) == 1
    assert mascota["vacunas"][0]["tipo"] == "Vacuna Antirrabica"
