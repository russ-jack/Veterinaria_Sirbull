import pytest
import models
from auth import get_password_hash
from datetime import datetime, timedelta


def test_list_usuarios_requires_admin(client, auth_headers):
    resp = client.get("/api/usuarios", headers=auth_headers("Recepcionista"))
    assert resp.status_code == 403


def test_create_usuario_success(client, auth_headers, db):
    payload = {"username": "nuevo_user", "rol": "Veterinario", "password": "secreto123"}
    resp = client.post("/api/usuarios", headers=auth_headers("Administrador"), json=payload)
    assert resp.status_code == 200
    data = resp.json()
    assert data["username"] == "nuevo_user"
    assert data["rol"] == "Veterinario"
    assert data["is_active"] is True

    guardado = db.query(models.Usuario).filter(models.Usuario.username == "nuevo_user").first()
    assert guardado is not None


def test_create_usuario_duplicate_username(client, auth_headers, create_test_users):
    payload = {"username": "admin_test", "rol": "Administrador", "password": "secreto123"}
    resp = client.post("/api/usuarios", headers=auth_headers("Administrador"), json=payload)
    assert resp.status_code == 400
    assert "ya existe" in resp.json()["detail"]


def test_create_usuario_invalid_rol(client, auth_headers):
    payload = {"username": "otro_user", "rol": "Cajero", "password": "secreto123"}
    resp = client.post("/api/usuarios", headers=auth_headers("Administrador"), json=payload)
    assert resp.status_code == 400
    assert "Rol inválido" in resp.json()["detail"]


def test_update_usuario_rol_and_password(client, auth_headers, db):
    user = models.Usuario(username="editable", hashed_password=get_password_hash("viejo"), rol=models.RolEnum.RECEPCIONISTA)
    db.add(user)
    db.commit()

    resp = client.put(
        f"/api/usuarios/{user.id}",
        headers=auth_headers("Administrador"),
        json={"rol": "Veterinario", "password": "nuevo_pass"},
    )
    assert resp.status_code == 200
    assert resp.json()["rol"] == "Veterinario"

    db.refresh(user)
    assert user.rol == models.RolEnum.VETERINARIO


def test_desactivar_usuario_impide_login(client, auth_headers, db):
    user = models.Usuario(username="candado", hashed_password=get_password_hash("pass"), rol=models.RolEnum.RECEPCIONISTA)
    db.add(user)
    db.commit()

    resp = client.put(
        f"/api/usuarios/{user.id}",
        headers=auth_headers("Administrador"),
        json={"is_active": False},
    )
    assert resp.status_code == 200
    assert resp.json()["is_active"] is False

    login = client.post("/token", data={"username": "candado", "password": "pass"})
    assert login.status_code == 401


def test_no_desactivar_propia_cuenta(client, auth_headers, create_test_users):
    admin = next(u for u in create_test_users if u.username == "admin_test")
    resp = client.put(
        f"/api/usuarios/{admin.id}",
        headers=auth_headers("Administrador"),
        json={"is_active": False},
    )
    assert resp.status_code == 400


def test_delete_usuario(client, auth_headers, db):
    user = models.Usuario(username="temporal", hashed_password=get_password_hash("x"), rol=models.RolEnum.CLIENTE)
    db.add(user)
    db.commit()

    resp = client.delete(f"/api/usuarios/{user.id}", headers=auth_headers("Administrador"))
    assert resp.status_code == 200
    assert db.query(models.Usuario).filter(models.Usuario.id == user.id).first() is None


def test_no_eliminar_propia_cuenta(client, auth_headers, create_test_users):
    admin = next(u for u in create_test_users if u.username == "admin_test")
    resp = client.delete(f"/api/usuarios/{admin.id}", headers=auth_headers("Administrador"))
    assert resp.status_code == 400


def test_cancelar_cita_staff_requiere_motivo(client, auth_headers, db):
    cliente = models.Cliente(dni="555444333", nombre="Cliente Motivo", telefono="555666777")
    db.add(cliente)
    db.commit()
    mascota = models.Mascota(nombre="Firulais", especie="Perro", cliente_id=cliente.id)
    db.add(mascota)
    db.commit()
    cita = models.Cita(mascota_id=mascota.id, motivo="Control", fecha_hora=datetime(2026, 9, 1, 10, 0))
    db.add(cita)
    db.commit()

    # Sin motivo -> 400
    resp = client.put(f"/api/citas/{cita.id}/estado?estado=Cancelada", headers=auth_headers("Recepcionista"))
    assert resp.status_code == 400
    assert "motivo" in resp.json()["detail"].lower()

    # Con motivo -> 200 y guarda motivo
    resp = client.put(
        f"/api/citas/{cita.id}/estado?estado=Cancelada",
        headers=auth_headers("Recepcionista"),
        params={"motivo_cancelacion": "El dueño no podrá asistir"},
    )
    assert resp.status_code == 200
    db.refresh(cita)
    assert cita.estado == models.EstadoCita.CANCELADA
    assert cita.motivo_cancelacion == "El dueño no podrá asistir"
