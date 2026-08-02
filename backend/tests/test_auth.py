import pytest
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

def test_rbac_recep_access_reportes_forbidden(client, auth_headers):
    # Recep cannot access reports
    headers = auth_headers("Recepcionista")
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
