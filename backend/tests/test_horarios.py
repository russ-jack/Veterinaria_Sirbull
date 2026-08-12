import models
from auth import create_access_token
from datetime import datetime, timedelta

def _headers(username, rol):
    token = create_access_token(data={"sub": username, "rol": rol}, expires_delta=timedelta(minutes=30))
    return {"Authorization": f"Bearer {token}"}

def _setup_cliente(db, username, dni, telefono):
    user = models.Usuario(username=username, hashed_password="x", rol=models.RolEnum.CLIENTE)
    db.add(user)
    db.commit()
    cliente = models.Cliente(dni=dni, nombre="Cliente Portal", telefono=telefono, usuario_id=user.id)
    db.add(cliente)
    db.commit()
    return cliente

def test_horarios_default(client, db):
    _setup_cliente(db, "cliente_horarios", "hora001", "telhora1")
    headers = _headers("cliente_horarios", "Cliente")
    resp = client.get("/api/configuracion/horarios", headers=headers)
    assert resp.status_code == 200
    data = resp.json()
    assert data["hora_inicio"] == "09:00"
    assert data["hora_fin"] == "18:00"
    assert 6 in data["dias"]

def test_update_horarios(client, db, auth_headers):
    headers = auth_headers("Administrador")
    payload = {"dias": [1, 2, 3, 4, 5], "hora_inicio": "10:00", "hora_fin": "16:00", "duracion_min": 60}
    resp = client.put("/api/configuracion/horarios", headers=headers, json=payload)
    assert resp.status_code == 200
    data = resp.json()
    assert data["hora_inicio"] == "10:00"
    assert data["hora_fin"] == "16:00"
    assert data["duracion_min"] == 60
    assert 6 not in data["dias"]

def test_update_horarios_invalidos(client, db, auth_headers):
    headers = auth_headers("Administrador")
    resp = client.put(
        "/api/configuracion/horarios",
        headers=headers,
        json={"dias": [1], "hora_inicio": "18:00", "hora_fin": "09:00", "duracion_min": 30},
    )
    assert resp.status_code == 400

def test_disponibilidad_dia_cerrado(client, db, auth_headers):
    headers = auth_headers("Administrador")
    client.put(
        "/api/configuracion/horarios",
        headers=headers,
        json={"dias": [1, 2, 3, 4, 5], "hora_inicio": "09:00", "hora_fin": "18:00", "duracion_min": 30},
    )
    # Domingo (7) no configurado
    resp = client.get("/api/citas/disponibilidad?fecha=2026-08-02", headers=headers)
    assert resp.status_code == 200
    data = resp.json()
    assert data["dia"] == 7
    assert data["disponible"] is False
    assert data["horarios"] == []

def test_disponibilidad_marca_ocupado(client, db, auth_headers):
    headers = auth_headers("Administrador")
    # Próximo lunes (evita fechas en el pasado)
    hoy = datetime.now().date()
    dias_para_lunes = (0 - hoy.weekday()) % 7 or 7
    fecha = hoy + timedelta(days=dias_para_lunes)
    cliente = models.Cliente(dni="disp001", nombre="Dueño", telefono="disp001")
    db.add(cliente)
    db.commit()
    mascota = models.Mascota(nombre="Rex", especie="Perro", cliente_id=cliente.id)
    db.add(mascota)
    db.commit()
    cita = models.Cita(
        fecha_hora=datetime.combine(fecha, datetime.min.time()).replace(hour=9),
        motivo="Vacunacion",
        mascota_id=mascota.id,
        estado=models.EstadoCita.PROGRAMADA,
    )
    db.add(cita)
    db.commit()

    resp = client.get(f"/api/citas/disponibilidad?fecha={fecha.isoformat()}", headers=headers)
    assert resp.status_code == 200
    data = resp.json()
    assert data["disponible"] is True
    horas = {s["hora"]: s["disponible"] for s in data["horarios"]}
    assert horas["09:00"] is False
    assert horas["09:30"] is True

def test_no_doble_reserva(client, db, auth_headers):
    headers = auth_headers("Recepcionista")
    cliente = models.Cliente(dni="doble001", nombre="Dueño", telefono="doble001")
    db.add(cliente)
    db.commit()
    mascota = models.Mascota(nombre="Luna", especie="Gato", cliente_id=cliente.id)
    db.add(mascota)
    db.commit()

    payload1 = {
        "fecha_hora": datetime(2026, 8, 4, 10, 0).isoformat(),
        "motivo": "Consulta",
        "mascota_id": mascota.id,
    }
    resp1 = client.post("/api/citas", headers=headers, json=payload1)
    assert resp1.status_code == 200

    payload2 = {
        "fecha_hora": datetime(2026, 8, 4, 10, 15).isoformat(),
        "motivo": "Vacunacion",
        "mascota_id": mascota.id,
    }
    resp2 = client.post("/api/citas", headers=headers, json=payload2)
    assert resp2.status_code == 409
