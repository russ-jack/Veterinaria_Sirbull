import re
import pytest
import models
from datetime import datetime, timedelta
from auth import verify_password
from seed import get_password_hash


def test_seed_password_hash_is_bcrypt_compatible():
    hashed_password = get_password_hash("admin123")
    assert verify_password("admin123", hashed_password)


def test_login_success(client, create_test_users):
    response = client.post(
        "/token",
        data={"username": "admin_test", "password": "pass"}
    )
    assert response.status_code == 200
    assert "access_token" in response.json()
    assert response.json()["token_type"] == "bearer"

def test_login_failure(client, create_test_users):
    response = client.post(
        "/token",
        data={"username": "admin_test", "password": "wrongpassword"}
    )
    assert response.status_code == 401
    assert response.json()["detail"] == "Incorrect username or password"

def test_login_with_email_staff(client, create_test_users):
    # El personal puede iniciar sesión con su correo en lugar del username
    response = client.post(
        "/token",
        data={"username": "admin@test.pe", "password": "pass"}
    )
    assert response.status_code == 200
    assert "access_token" in response.json()

def test_login_with_email_cliente(client, db):
    # Un cliente registrado con correo en la tabla Cliente también entra con ese correo
    user = models.Usuario(username="cliente_mail", hashed_password=get_password_hash("pass"), rol=models.RolEnum.CLIENTE)
    db.add(user)
    db.flush()
    db.add(models.Cliente(dni="11112222", nombre="Cliente Mail", telefono="911122233", email="cliente@mail.pe", usuario_id=user.id))
    db.commit()

    response = client.post("/token", data={"username": "cliente@mail.pe", "password": "pass"})
    assert response.status_code == 200
    assert "access_token" in response.json()

def test_rbac_admin_access_ventas(client, auth_headers):
    # Admin can post ventas
    headers = auth_headers("Administrador")
    # Missing payload, but should pass auth (gives 422 not 401/403)
    response = client.post("/api/ventas", headers=headers, json={})
    assert response.status_code == 422

def test_rbac_vet_access_ventas_forbidden(client, auth_headers):
    # Vet cannot post ventas
    headers = auth_headers("Veterinario")
    response = client.post("/api/ventas", headers=headers, json={})
    assert response.status_code == 403
    assert response.json()["detail"] == "No tienes permisos suficientes para realizar esta acción"

def test_rbac_recep_access_reportes_allowed(client, auth_headers):
    # Recepcionista puede ver reportes
    headers = auth_headers("Recepcionista")
    response = client.get("/api/reportes/ventas", headers=headers)
    assert response.status_code == 200

def test_rbac_vet_access_reportes_forbidden(client, auth_headers):
    # Veterinario NO puede ver reportes financieros
    headers = auth_headers("Veterinario")
    response = client.get("/api/reportes/ventas", headers=headers)
    assert response.status_code == 403

def test_rbac_admin_delete_cliente(client, auth_headers):
    headers = auth_headers("Administrador")
    response = client.delete("/api/clientes/999", headers=headers)
    assert response.status_code == 404 # Auth passed, but client not found

def test_rbac_recep_delete_cliente_forbidden(client, auth_headers):
    headers = auth_headers("Recepcionista")
    response = client.delete("/api/clientes/999", headers=headers)
    assert response.status_code == 403


def test_rbac_vet_ve_stock_pero_no_compras(client, auth_headers):
    headers = auth_headers("Veterinario")
    # El veterinario sí consulta el stock de productos (para recetar/vacunar)
    assert client.get("/api/productos", headers=headers).status_code == 200
    # Pero NO ve proveedores ni ingresos de mercadería (gestión de compras)
    assert client.get("/api/proveedores", headers=headers).status_code == 403
    assert client.get("/api/ingresos", headers=headers).status_code == 403


def _token_del_correo(capsys):
    """Extrae el token real desde el enlace impreso en la consola por el backend."""
    out = capsys.readouterr().out
    m = re.search(r"Enlace: (\S+)", out)
    assert m, "No se imprimió el enlace de recuperación en la consola"
    return m.group(1).split("token=")[1]


def test_recuperar_password_email_inexistente(client, create_test_users):
    # Nunca revelar si el correo existe o no (evita enumeración de cuentas)
    response = client.post("/api/recuperar-password", json={"email": "noexiste@test.pe"})
    assert response.status_code == 200
    assert "registrado" in response.json()["detail"]


def test_recuperar_password_staff_por_email(client, create_test_users, db, capsys):
    response = client.post("/api/recuperar-password", json={"email": "admin@test.pe"})
    assert response.status_code == 200
    # En modo demo (dev) el token se devuelve directo para facilitar la presentación
    assert "reset_token" in response.json()
    token = _token_del_correo(capsys)
    admin = db.query(models.Usuario).filter(models.Usuario.username == "admin_test").first()
    reset = db.query(models.PasswordResetToken).filter(
        models.PasswordResetToken.usuario_id == admin.id
    ).first()
    assert reset is not None
    assert not reset.used
    assert reset.expires_at > datetime.utcnow()
    assert len(token) > 20


def test_reset_password_flujo_completo(client, create_test_users, db, capsys):
    # 1. Solicitar recuperación
    client.post("/api/recuperar-password", json={"email": "admin@test.pe"})
    token = _token_del_correo(capsys)

    # 2. Restablecer con la nueva contraseña
    response = client.post("/api/reset-password", json={"token": token, "new_password": "nueva_clave123"})
    assert response.status_code == 200

    # 3. El usuario ya inicia sesión con la nueva contraseña
    login = client.post("/token", data={"username": "admin_test", "password": "nueva_clave123"})
    assert login.status_code == 200
    assert "access_token" in login.json()

    # 4. El token es de un solo uso
    response = client.post("/api/reset-password", json={"token": token, "new_password": "otra_clave"})
    assert response.status_code == 400


def test_reset_password_token_expirado(client, create_test_users, db, capsys):
    client.post("/api/recuperar-password", json={"email": "vet@test.pe"})
    token = _token_del_correo(capsys)
    vet = db.query(models.Usuario).filter(models.Usuario.username == "vet_test").first()
    reset = db.query(models.PasswordResetToken).filter(
        models.PasswordResetToken.usuario_id == vet.id
    ).first()
    reset.expires_at = datetime.utcnow() - timedelta(minutes=1)
    db.commit()

    response = client.post("/api/reset-password", json={"token": token, "new_password": "otra_clave"})
    assert response.status_code == 400
    assert "expirado" in response.json()["detail"]


def test_reset_password_token_invalido(client, create_test_users):
    response = client.post("/api/reset-password", json={"token": "token-que-no-existe", "new_password": "otra_clave"})
    assert response.status_code == 400
    assert "inválido" in response.json()["detail"]
