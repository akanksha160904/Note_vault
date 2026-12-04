
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.engine import make_url
from sqlalchemy.orm import sessionmaker

from app.config import settings
from app.database import Base, get_db
from app.main import app

# Import the models so SQLAlchemy knows which tables to create.
from app.models import Note, User
from app.models.note_tags import note_tags


# Build a separate database URL for testing.
database_url = make_url(settings.database_url).set(database="notes_test")

# Safety check: never run these tests against the main database.
if database_url.database != "notes_test":
    raise RuntimeError("Tests must use the notes_test database.")

test_engine = create_engine(database_url, pool_pre_ping=True)

TestingSessionLocal = sessionmaker(
    bind=test_engine,
    autoflush=False,
    expire_on_commit=False,
)


# Prepare a clean test database.
@pytest.fixture(scope="session", autouse=True)
def setup_test_database():
    Base.metadata.drop_all(bind=test_engine)
    Base.metadata.create_all(bind=test_engine)

    yield

    Base.metadata.drop_all(bind=test_engine)
    test_engine.dispose()


# Give each test its own database session.
@pytest.fixture
def db_session():
    db = TestingSessionLocal()

    try:
        yield db
    finally:
        db.close()


# Make FastAPI use the test database instead of the main database.
@pytest.fixture
def client(db_session):
    def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db

    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.clear()
