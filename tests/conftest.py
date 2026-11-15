import os

import pytest
from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from fastapi.testclient import TestClient

from main import app
from database import Base
from authentication import get_db

# Import models so SQLAlchemy registers all model tables
from models import User, Ticket, Comment, AuditLog


# Load environment variables
load_dotenv()

TEST_DATABASE_URL = os.getenv("TEST_DATABASE_URL")

if not TEST_DATABASE_URL:
    raise RuntimeError("TEST_DATABASE_URL is missing from .env")


# Create a separate engine for testing
test_engine = create_engine(TEST_DATABASE_URL)


# Create all tables before running tests
@pytest.fixture(scope="session", autouse=True)
def create_test_tables():
    Base.metadata.create_all(bind=test_engine)

    yield

    Base.metadata.drop_all(bind=test_engine)


# Create an isolated database session for each test
@pytest.fixture()
def db_session(create_test_tables):
    connection = test_engine.connect()
    transaction = connection.begin()

    TestingSessionLocal = sessionmaker(
        autocommit=False,
        autoflush=False,
        bind=connection
    )

    db = TestingSessionLocal()

    yield db

    db.close()
    transaction.rollback()
    connection.close()


# Override the application's database dependency
@pytest.fixture()
def client(db_session):
    def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()