import pytest
import models
from auth import create_access_token
from datetime import datetime, timedelta

@pytest.fixture
def setup_clinica(db):
    cliente = models.Cliente(dni="123987456", nombre="Cliente Ordenes", telefono="555987654")
    db.add(cliente)
    db.commit()
    mascota = models.Mascota(nombre="Rocky", especie="Perro", cliente_id=cliente.id)
    db.add(mascota)
    db.commit()
    hemograma = models.ExamenAuxiliar(nombre="Hemograma completo", descripcion="Conteo sanguíneo", precio=45.0)
    db.add(hemograma)
    db.commit()
    return {
        "cliente_id": cliente.id,
        "mascota_id": mascota.id,
        "examen_id": hemograma.id,
    }

# --- CRUD Exámenes Auxiliares ---

def test_admin_crea_examen_auxiliar(client, auth_headers):
    headers = auth_headers("Administrador")
    resp = client.post("/api/examenes-auxiliares", headers=headers, json={
        "nombre": "Ecografía abdominal",
        "descripcion": "Estudio de órganos internos",
        "precio": 120.0,
        "tiempo_estimado": "25 min",
    })
    assert resp.status_code == 200
    data = resp.json()
    assert data["nombre"] == "Ecografía abdominal"
    assert data["precio"] == 120.0
    assert data["activo"] is True

def test_admin_crea_examen_duplicado_rechazado(client, auth_headers, setup_clinica):
    headers = auth_headers("Administrador")
    resp = client.post("/api/examenes-auxiliares", headers=headers, json={"nombre": "Hemograma completo"})
    assert resp.status_code == 400
    assert "existe" in resp.json()["detail"]

def test_recepcionista_no_puede_crear_examen(client, auth_headers):
    headers = auth_headers("Recepcionista")
    resp = client.post("/api/examenes-auxiliares", headers=headers, json={"nombre": "Rayos X"})
    assert resp.status_code == 403

def test_recepcionista_y_cliente_pueden_listar_examenes(client, db, auth_headers, setup_clinica):
    recep = auth_headers("Recepcionista")
    resp = client.get("/api/examenes-auxiliares", headers=recep)
    assert resp.status_code == 200
    assert any(e["nombre"] == "Hemograma completo" for e in resp.json())

    user = models.Usuario(username="cliente_ve_examenes", hashed_password="x", rol=models.RolEnum.CLIENTE)
    db.add(user)
    db.commit()
    cliente = models.Cliente(dni="999888777", nombre="C Ver", telefono="555999888", usuario_id=user.id)
    db.add(cliente)
    db.commit()
    token = create_access_token(data={"sub": user.username, "rol": "Cliente"}, expires_delta=timedelta(minutes=30))
    resp2 = client.get("/api/examenes-auxiliares", headers={"Authorization": f"Bearer {token}"})
    assert resp2.status_code == 200

def test_admin_elimina_examen(client, auth_headers, setup_clinica):
    headers = auth_headers("Administrador")
    resp = client.delete(f"/api/examenes-auxiliares/{setup_clinica['examen_id']}", headers=headers)
    assert resp.status_code == 200
    restantes = client.get("/api/examenes-auxiliares", headers=headers).json()
    assert all(e["id"] != setup_clinica["examen_id"] for e in restantes)

# --- Ordenes médicas al atender una cita ---

@pytest.fixture
def setup_cita_examen(db, setup_clinica):
    cita = models.Cita(
        fecha_hora=datetime.now() + timedelta(days=1),
        motivo="Examen de rutina",
        tipo="Examen auxiliar",
        examen_auxiliar_id=setup_clinica["examen_id"],
        mascota_id=setup_clinica["mascota_id"],
        estado=models.EstadoCita.PROGRAMADA,
    )
    db.add(cita)
    db.flush()
    db.add(models.OrdenExamen(cita_id=cita.id, examen_auxiliar_id=setup_clinica["examen_id"], estado="PENDIENTE"))
    db.commit()
    return {"cita_id": cita.id, **setup_clinica}

def test_atender_cita_con_receta_examen_y_referencia(client, auth_headers, setup_cita_examen):
    headers = auth_headers("Veterinario")
    payload = {
        "diagnostico": "Dermatitis",
        "tratamiento": "Aplicar crema tópica",
        "peso": 12.0,
        "recetas": [
            {"nombre_medicamento": "Amoxicilina", "dosis": "250 mg c/12h", "cantidad": "1 caja", "indicaciones": "Por 7 días"}
        ],
        "examenes": [
            {"examen_auxiliar_id": setup_cita_examen["examen_id"], "resultado": "Leucocitos elevados", "observaciones": "Muestra tomada"}
        ],
        "referencia": {
            "centro_destino": "Clinica Vet Norte",
            "especialidad": "Dermatología",
            "motivo": "Requiere evaluación especializada",
        },
    }
    resp = client.post(f"/api/citas/{setup_cita_examen['cita_id']}/atender", headers=headers, json=payload)
    assert resp.status_code == 200

    hist = client.get(f"/api/mascotas/{setup_cita_examen['mascota_id']}/historial", headers=headers).json()
    assert len(hist["recetas"]) == 1
    assert hist["recetas"][0]["nombre_medicamento"] == "Amoxicilina"
    assert hist["recetas"][0]["dosis"] == "250 mg c/12h"
    assert len(hist["examenes"]) == 1
    assert hist["examenes"][0]["estado"] == "REALIZADO"
    assert hist["examenes"][0]["resultado"] == "Leucocitos elevados"
    assert len(hist["referencias"]) == 1
    assert hist["referencias"][0]["centro_destino"] == "Clinica Vet Norte"

    # La orden creada al agendar la cita de examen queda REALIZADA al atender
    examenes = client.get(f"/api/mascotas/{setup_cita_examen['mascota_id']}/examenes", headers=headers).json()
    assert all(e["estado"] == "REALIZADO" for e in examenes)

def test_receta_sin_stock_permitida(client, auth_headers, setup_consulta_data_factory):
    headers = auth_headers("Veterinario")
    data = setup_consulta_data_factory
    resp = client.post(
        f"/api/mascotas/{data['mascota_id']}/consultas",
        headers=headers,
        json={
            "diagnostico": "Dx",
            "tratamiento": "Tx",
            "recetas": [{"nombre_medicamento": "Medicamento sin stock", "dosis": "1 ml/día", "cantidad": "10 ml"}],
        },
    )
    assert resp.status_code == 200
    recetas = client.get(f"/api/mascotas/{data['mascota_id']}/recetas", headers=headers).json()
    assert len(recetas) == 1
    assert recetas[0]["nombre_medicamento"] == "Medicamento sin stock"

@pytest.fixture
def setup_consulta_data_factory(db):
    cliente = models.Cliente(dni="777333111", nombre="Cliente Receta", telefono="555777333")
    db.add(cliente)
    db.commit()
    mascota = models.Mascota(nombre="Bella", especie="Gato", cliente_id=cliente.id)
    db.add(mascota)
    db.commit()
    return {"cliente_id": cliente.id, "mascota_id": mascota.id}

# --- Cliente ve sus órdenes médicas ---

def test_ordenes_medicas_mias_cliente(client, db, auth_headers, setup_cita_examen):
    user = models.Usuario(username="cliente_ordenes", hashed_password="x", rol=models.RolEnum.CLIENTE)
    db.add(user)
    db.commit()
    cliente = models.Cliente(dni="111222333", nombre="Dueño Ordenes", telefono="555222111", usuario_id=user.id)
    db.add(cliente)
    db.commit()
    mascota = db.query(models.Mascota).get(setup_cita_examen["mascota_id"])
    mascota.cliente_id = cliente.id
    db.commit()

    token = create_access_token(data={"sub": user.username, "rol": "Cliente"}, expires_delta=timedelta(minutes=30))
    headers = {"Authorization": f"Bearer {token}"}

    # El cliente agenda una cita de examen
    cita = client.post("/api/citas", headers=headers, json={
        "fecha_hora": (datetime.now() + timedelta(days=2)).isoformat(),
        "motivo": "Chequeo",
        "tipo": "Examen auxiliar",
        "examen_auxiliar_id": setup_cita_examen["examen_id"],
        "mascota_id": mascota.id,
    })
    assert cita.status_code == 200
    assert cita.json()["tipo"] == "Examen auxiliar"

    resp = client.get("/api/ordenes-medicas/mias", headers=headers)
    assert resp.status_code == 200
    data = resp.json()
    assert len(data["examenes"]) >= 1
    assert all(e["estado"] == "PENDIENTE" or e["estado"] == "REALIZADO" for e in data["examenes"])

def test_ordenes_medicas_cliente_ajeno_forbidden(client, db, setup_cita_examen):
    user = models.Usuario(username="cliente_ajeno_ord", hashed_password="x", rol=models.RolEnum.CLIENTE)
    db.add(user)
    db.commit()
    cliente = models.Cliente(dni="444555666", nombre="Ajeno", telefono="555444666", usuario_id=user.id)
    db.add(cliente)
    db.commit()
    token = create_access_token(data={"sub": user.username, "rol": "Cliente"}, expires_delta=timedelta(minutes=30))
    headers = {"Authorization": f"Bearer {token}"}

    resp = client.get(f"/api/mascotas/{setup_cita_examen['mascota_id']}/recetas", headers=headers)
    assert resp.status_code == 403
