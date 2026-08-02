import models
from auth import create_access_token
from datetime import datetime, timedelta, date

def _headers_cliente(username):
    token = create_access_token(data={"sub": username, "rol": "Cliente"}, expires_delta=timedelta(minutes=30))
    return {"Authorization": f"Bearer {token}"}

def _setup_cliente(db, username, dni, telefono):
    user = models.Usuario(username=username, hashed_password="x", rol=models.RolEnum.CLIENTE)
    db.add(user)
    db.commit()
    cliente = models.Cliente(dni=dni, nombre="Cliente Portal", telefono=telefono, usuario_id=user.id)
    db.add(cliente)
    db.commit()
    return cliente

def test_cliente_me(client, db):
    cliente = _setup_cliente(db, "cliente_test", "cli001", "tel001")
    headers = _headers_cliente("cliente_test")
    resp = client.get("/api/clientes/me", headers=headers)
    assert resp.status_code == 200
    assert resp.json()["nombre"] == "Cliente Portal"
    assert resp.json()["dni"] == cliente.dni

def test_cliente_me_sin_perfil(client, db):
    db.add(models.Usuario(username="cliente_sin_perfil", hashed_password="x", rol=models.RolEnum.CLIENTE))
    db.commit()
    headers = _headers_cliente("cliente_sin_perfil")
    resp = client.get("/api/clientes/me", headers=headers)
    assert resp.status_code == 404

def test_cliente_citas_mias_y_cancelar(client, db):
    cliente = _setup_cliente(db, "cliente_test", "cli001", "tel001")
    mascota = models.Mascota(nombre="Firulais", especie="Perro", cliente_id=cliente.id)
    db.add(mascota)
    db.commit()
    cita = models.Cita(
        fecha_hora=datetime.now() + timedelta(days=2),
        motivo="Vacunacion",
        mascota_id=mascota.id,
        estado=models.EstadoCita.PROGRAMADA,
    )
    db.add(cita)
    db.commit()

    headers = _headers_cliente("cliente_test")
    resp = client.get("/api/citas/mias", headers=headers)
    assert resp.status_code == 200
    data = resp.json()
    assert len(data) == 1
    assert data[0]["mascota_nombre"] == "Firulais"

    cancel_resp = client.put(
        f"/api/citas/{cita.id}/cancelar",
        headers=headers,
        json={"motivo_cancelacion": "Imprevisto del dueño"},
    )
    assert cancel_resp.status_code == 200
    assert cancel_resp.json()["estado"] == "Cancelada"
    assert cancel_resp.json()["motivo_cancelacion"] == "Imprevisto del dueño"

def test_cliente_no_cancela_cita_ajena(client, db):
    _setup_cliente(db, "cliente_owner", "cli001", "tel001")
    otro = _setup_cliente(db, "cliente_test", "cli002", "tel002")
    mascota_otro = models.Mascota(nombre="Ajeno", especie="Gato", cliente_id=otro.id)
    db.add(mascota_otro)
    db.commit()
    cita = models.Cita(
        fecha_hora=datetime.now() + timedelta(days=2),
        motivo="Control",
        mascota_id=mascota_otro.id,
        estado=models.EstadoCita.PROGRAMADA,
    )
    db.add(cita)
    db.commit()

    headers = _headers_cliente("cliente_owner")
    resp = client.put(
        f"/api/citas/{cita.id}/cancelar",
        headers=headers,
        json={"motivo_cancelacion": "No deberia poder"},
    )
    assert resp.status_code == 403

def test_cliente_historial_mascota(client, db):
    cliente = _setup_cliente(db, "cliente_test", "cli001", "tel001")
    mascota = models.Mascota(nombre="Michi", especie="Gato", cliente_id=cliente.id)
    db.add(mascota)
    db.commit()

    vacuna = models.Vacuna(
        tipo="Antirrabica",
        fecha_aplicacion=date.today(),
        proxima_dosis=date.today() + timedelta(days=365),
        mascota_id=mascota.id,
        veterinario_id=1,
    )
    consulta = models.Consulta(
        diagnostico="Otitis",
        tratamiento="Antibiotico 7 dias",
        peso=4.2,
        mascota_id=mascota.id,
        veterinario_id=1,
    )
    db.add_all([vacuna, consulta])
    db.commit()

    headers = _headers_cliente("cliente_test")
    resp = client.get(f"/api/mascotas/{mascota.id}/historial", headers=headers)
    assert resp.status_code == 200
    data = resp.json()
    assert len(data["vacunas"]) == 1
    assert data["vacunas"][0]["tipo"] == "Antirrabica"
    assert len(data["consultas"]) == 1
    assert data["consultas"][0]["diagnostico"] == "Otitis"

def test_cliente_historial_ajeno_forbidden(client, db):
    _setup_cliente(db, "cliente_owner", "cli001", "tel001")
    otro = _setup_cliente(db, "cliente_test", "cli002", "tel002")
    mascota_otro = models.Mascota(nombre="Ajeno", especie="Gato", cliente_id=otro.id)
    db.add(mascota_otro)
    db.commit()

    headers = _headers_cliente("cliente_owner")
    resp = client.get(f"/api/mascotas/{mascota_otro.id}/historial", headers=headers)
    assert resp.status_code == 403
