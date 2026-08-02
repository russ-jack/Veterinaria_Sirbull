import pytest
import models
from datetime import datetime, timedelta

@pytest.fixture
def setup_consulta_data(db):
    cliente = models.Cliente(dni="111333999", nombre="Cliente Consulta", telefono="555333444")
    db.add(cliente)
    db.commit()
    mascota = models.Mascota(nombre="Luna", especie="Gato", cliente_id=cliente.id)
    db.add(mascota)
    db.commit()
    return {"cliente_id": cliente.id, "mascota_id": mascota.id}

def test_create_consulta_veterinario(client, auth_headers, setup_consulta_data):
    headers = auth_headers("Veterinario")
    payload = {
        "diagnostico": "Otitis externa",
        "tratamiento": "Antibiotico 7 dias",
        "peso": 4.5,
    }
    response = client.post(
        f"/api/mascotas/{setup_consulta_data['mascota_id']}/consultas",
        headers=headers,
        json=payload,
    )
    assert response.status_code == 200
    data = response.json()
    assert data["diagnostico"] == "Otitis externa"
    assert data["tratamiento"] == "Antibiotico 7 dias"
    assert data["peso"] == 4.5
    assert data["mascota_id"] == setup_consulta_data["mascota_id"]

    hist = client.get(f"/api/mascotas/{setup_consulta_data['mascota_id']}/historial", headers=headers)
    assert hist.status_code == 200
    assert len(hist.json()["consultas"]) == 1
    assert hist.json()["consultas"][0]["diagnostico"] == "Otitis externa"

def test_consulta_no_autorizado_recepcionista(client, auth_headers, setup_consulta_data):
    headers = auth_headers("Recepcionista")
    payload = {
        "diagnostico": "Control",
        "tratamiento": "Ninguno",
    }
    response = client.post(
        f"/api/mascotas/{setup_consulta_data['mascota_id']}/consultas",
        headers=headers,
        json=payload,
    )
    assert response.status_code == 403

def test_get_clientes_serializa_consultas(client, auth_headers, setup_consulta_data):
    headers = auth_headers("Administrador")
    client.post(
        f"/api/mascotas/{setup_consulta_data['mascota_id']}/consultas",
        headers=headers,
        json={"diagnostico": "Gastritis", "tratamiento": "Dieta blanda"},
    )

    resp = client.get("/api/clientes", headers=headers)
    assert resp.status_code == 200
    cliente = next(c for c in resp.json() if c["id"] == setup_consulta_data["cliente_id"])
    mascota = next(m for m in cliente["mascotas"] if m["id"] == setup_consulta_data["mascota_id"])
    assert len(mascota["consultas"]) == 1
    assert mascota["consultas"][0]["diagnostico"] == "Gastritis"

@pytest.fixture
def setup_cita_para_atender(db, setup_consulta_data):
    cita = models.Cita(
        fecha_hora=datetime.now() + timedelta(days=1),
        motivo="Control de peso",
        mascota_id=setup_consulta_data["mascota_id"],
        estado=models.EstadoCita.PROGRAMADA,
    )
    db.add(cita)
    db.commit()
    return {"cita_id": cita.id, **setup_consulta_data}

def test_atender_cita_marca_completada_y_crea_consulta(client, auth_headers, setup_cita_para_atender):
    headers = auth_headers("Veterinario")
    payload = {
        "diagnostico": "Obesidad leve",
        "tratamiento": "Dieta y ejercicio",
        "peso": 8.5,
    }
    response = client.post(
        f"/api/citas/{setup_cita_para_atender['cita_id']}/atender",
        headers=headers,
        json=payload,
    )
    assert response.status_code == 200
    data = response.json()
    assert data["diagnostico"] == "Obesidad leve"
    assert data["peso"] == 8.5
    assert data["cita_id"] == setup_cita_para_atender["cita_id"]
    assert data["cita_motivo"] == "Control de peso"

    # La cita queda Completada
    citas = client.get("/api/citas", headers=headers).json()
    cita = next(c for c in citas if c["id"] == setup_cita_para_atender["cita_id"])
    assert cita["estado"] == "Completada"

    # Aparece en el historial
    hist = client.get(f"/api/mascotas/{setup_cita_para_atender['mascota_id']}/historial", headers=headers).json()
    assert len(hist["consultas"]) == 1
    assert hist["consultas"][0]["cita_motivo"] == "Control de peso"

def test_atender_cita_dos_veces_rechazado(client, auth_headers, setup_cita_para_atender):
    headers = auth_headers("Veterinario")
    payload = {"diagnostico": "Dx", "tratamiento": "Tx", "peso": 5.0}
    first = client.post(
        f"/api/citas/{setup_cita_para_atender['cita_id']}/atender",
        headers=headers,
        json=payload,
    )
    assert first.status_code == 200

    second = client.post(
        f"/api/citas/{setup_cita_para_atender['cita_id']}/atender",
        headers=headers,
        json=payload,
    )
    assert second.status_code == 400
    assert "ya fue atendida" in second.json()["detail"]

def test_atender_cita_recepcionista_forbidden(client, auth_headers, setup_cita_para_atender):
    headers = auth_headers("Recepcionista")
    response = client.post(
        f"/api/citas/{setup_cita_para_atender['cita_id']}/atender",
        headers=headers,
        json={"diagnostico": "Dx", "tratamiento": "Tx", "peso": 5.0},
    )
    assert response.status_code == 403

# --- RF-009: Reprogramación de Citas ---
@pytest.fixture
def setup_reprogramar_data(db):
    cliente = models.Cliente(dni="555777999", nombre="Cliente Reprograma", telefono="555666777")
    db.add(cliente)
    db.commit()
    mascota1 = models.Mascota(nombre="Max", especie="Perro", cliente_id=cliente.id)
    mascota2 = models.Mascota(nombre="Leo", especie="Gato", cliente_id=cliente.id)
    db.add_all([mascota1, mascota2])
    db.commit()
    cita = models.Cita(
        fecha_hora=datetime.now() + timedelta(days=3),
        motivo="Vacunación",
        mascota_id=mascota1.id,
        estado=models.EstadoCita.PROGRAMADA,
    )
    db.add(cita)
    db.commit()
    return {
        "cliente_id": cliente.id,
        "mascota1_id": mascota1.id,
        "mascota2_id": mascota2.id,
        "cita_id": cita.id,
    }

def test_reprogramar_cita_recepcionista(client, auth_headers, setup_reprogramar_data):
    headers = auth_headers("Recepcionista")
    nueva = datetime.now() + timedelta(days=5)
    response = client.put(
        f"/api/citas/{setup_reprogramar_data['cita_id']}/reprogramar",
        headers=headers,
        json={"fecha_hora": nueva.isoformat()},
    )
    assert response.status_code == 200
    assert response.json()["fecha_hora"] == nueva.isoformat()

def test_reprogramar_horario_ocupado_conflict(client, auth_headers, setup_reprogramar_data):
    headers = auth_headers("Recepcionista")
    ocupada = datetime.now() + timedelta(days=4)
    response = client.post(
        "/api/citas",
        headers=headers,
        json={"mascota_id": setup_reprogramar_data["mascota2_id"], "fecha_hora": ocupada.isoformat(), "motivo": "Ocupa"},
    )
    assert response.status_code == 200

    conflict = client.put(
        f"/api/citas/{setup_reprogramar_data['cita_id']}/reprogramar",
        headers=headers,
        json={"fecha_hora": ocupada.isoformat()},
    )
    assert conflict.status_code == 409
    assert "ocupado" in conflict.json()["detail"]

def test_reprogramar_cita_cliente_ajena_forbidden(client, db, setup_reprogramar_data):
    from auth import create_access_token
    user = models.Usuario(username="otro_cliente", hashed_password="x", rol=models.RolEnum.CLIENTE)
    db.add(user)
    db.commit()
    otro = models.Cliente(dni="999555333", nombre="Otro", telefono="999000111", usuario_id=user.id)
    db.add(otro)
    db.commit()
    token = create_access_token(
        data={"sub": user.username, "rol": "Cliente"}, expires_delta=timedelta(minutes=30)
    )
    headers = {"Authorization": f"Bearer {token}"}
    response = client.put(
        f"/api/citas/{setup_reprogramar_data['cita_id']}/reprogramar",
        headers=headers,
        json={"fecha_hora": (datetime.now() + timedelta(days=5)).isoformat()},
    )
    assert response.status_code == 403
