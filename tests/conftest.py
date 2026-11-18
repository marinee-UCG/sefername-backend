import pytest
from fastapi.testclient import TestClient

from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.core.config import settings
from app.database import Base,get_db
from app.main import app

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