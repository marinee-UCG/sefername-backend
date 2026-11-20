import pytest
from fastapi.testclient import TestClient

from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.core.rate_limit import extract_throttle,login_throttle,register_throttle
from app.core.config import settings
from app.database import Base,get_db
from app.main import app

from app.models.port import Port

if settings.test_database_url is None:
    raise RuntimeError("TEST_DATABASE_URL is not set in .env")

if settings.test_database_url == settings.database_url:
    raise RuntimeError("Tests must not use the real database")

engine=create_engine(settings.test_database_url)

@pytest.fixture(scope="session",autouse=True)
def create_tables():
    Base.metadata.create_all(engine)
    yield
    Base.metadata.drop_all(engine)

@pytest.fixture
def db_session():
    connection=engine.connect()
    transaction=connection.begin()
    session=Session(bind=connection,join_transaction_mode="create_savepoint")
    yield session
    session.close()
    transaction.rollback()
    connection.close()

@pytest.fixture
def client(db_session):
    def override_get_db():
        yield db_session
    app.dependency_overrides[get_db]=override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture
def auth_client(client):
    client.post("/auth/register",json={"email":"sailor@example.com","password":"secret123"})
    client.post("/auth/login",data={"username":"sailor@example.com","password":"secret123"})
    return client

@pytest.fixture(autouse=True)
def reset_rate_limits():
    login_throttle.clear()
    register_throttle.clear()
    extract_throttle.clear()

@pytest.fixture
def ports(db_session):
    istanbul=Port(name="Istanbul",country_code="TR",locode="TRIST",lat=41.01,lon=28.97)
    mersin=Port(locode="TRMER",name="Mersin",country_code="TR",lat=36.80,lon=34.63)
    db_session.add_all([istanbul,mersin])
    db_session.flush()
    return {"istanbul":istanbul,"mersin":mersin}