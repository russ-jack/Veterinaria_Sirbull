import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from main import app, get_db
import main
from database import Base
import models
from auth import get_password_hash, create_access_token
from datetime import timedelta

# El rate limiter (5/min por IP) interfiere con la suite completa de tests,
# que comparte la misma IP de TestClient y hace muchos POST /token.
main.limiter.enabled = False

# In-memory SQLite for testing
SQLALCHEMY_DATABASE_URL = "sqlite:///:memory:"

engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

@pytest.fixture(scope="session")
def db_engine():
    Base.metadata.create_all(bind=engine)
    yield engine
    Base.metadata.drop_all(bind=engine)

@pytest.fixture(scope="function")
def db(db_engine):
    connection = db_engine.connect()
    transaction = connection.begin()
    session = TestingSessionLocal(bind=connection)
    yield session
    session.close()
    transaction.rollback()
    connection.close()

@pytest.fixture(scope="function")
def client(db):
    def override_get_db():
        try:
            yield db
        finally:
            pass
    
    app.dependency_overrides[get_db] = override_get_db
    import auth
    app.dependency_overrides[auth.get_db] = override_get_db
    yield TestClient(app)
    del app.dependency_overrides[get_db]
    del app.dependency_overrides[auth.get_db]

@pytest.fixture
def create_test_users(db):
    users = [
        models.Usuario(username="admin_test", hashed_password=get_password_hash("pass"), rol=models.RolEnum.ADMIN, email="admin@test.pe"),
        models.Usuario(username="vet_test", hashed_password=get_password_hash("pass"), rol=models.RolEnum.VETERINARIO, email="vet@test.pe"),
        models.Usuario(username="recep_test", hashed_password=get_password_hash("pass"), rol=models.RolEnum.RECEPCIONISTA, email="recep@test.pe")
    ]
    db.add_all(users)
    db.commit()
    return users

@pytest.fixture
def auth_headers(create_test_users):
    def _get_headers(role: str):
        username_map = {
            "Administrador": "admin_test",
            "Veterinario": "vet_test",
            "Recepcionista": "recep_test"
        }
        username = username_map.get(role, f"{role.lower()}_test")
        token = create_access_token(data={"sub": username, "rol": role}, expires_delta=timedelta(minutes=30))
        return {"Authorization": f"Bearer {token}"}
    return _get_headers
