import os
import pytest

from dotenv import load_dotenv
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker


# ==========================================
# BLOCK CLOUD DATABASE CONFIGURATION
# ==========================================

load_dotenv()

if os.getenv("DATABASE_URL", "").strip():
    raise RuntimeError(
        "Automated tests cannot run with DATABASE_URL configured. "
        "Use the local PostgreSQL configuration instead."
    )


from database import Base, DATABASE_URL, get_db
import models


# ==========================================
# TEST DATABASE CONFIGURATION
# ==========================================

TEST_DATABASE_NAME = "applytrack_test"

ALLOWED_TEST_HOSTS = {
    "localhost",
    "127.0.0.1",
    "::1"
}

if DATABASE_URL.get_backend_name() != "postgresql":
    raise RuntimeError(
        "Tests require PostgreSQL."
    )

if DATABASE_URL.host not in ALLOWED_TEST_HOSTS:
    raise RuntimeError(
        "Automated tests require a local PostgreSQL server."
    )

if DATABASE_URL.database != "applytrack":
    raise RuntimeError(
        "Tests must start from the local applytrack configuration."
    )

TEST_DATABASE_URL = DATABASE_URL.set(
    database=TEST_DATABASE_NAME
)

if TEST_DATABASE_URL.database != TEST_DATABASE_NAME:
    raise RuntimeError(
        "Unsafe database configuration."
    )

if TEST_DATABASE_URL.database == DATABASE_URL.database:
    raise RuntimeError(
        "Test database cannot be the main database."
    )

if TEST_DATABASE_URL.host not in ALLOWED_TEST_HOSTS:
    raise RuntimeError(
        "Remote test database connections are prohibited."
    )

if TEST_DATABASE_URL.query:
    raise RuntimeError(
        "Unexpected test database connection parameters."
    )


from main import app, limiter


test_engine = create_engine(
    TEST_DATABASE_URL,
    pool_pre_ping=True,
    connect_args={
        "connect_timeout": 10
    }
)

TestingSessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=test_engine
)


# ==========================================
# VERIFY SAFE DATABASE CONNECTION
# ==========================================

def verify_test_database(connection):

    result = connection.execute(
        text(
            "SELECT current_database(), "
            "host(inet_server_addr())"
        )
    ).one()

    database_name = result[0]
    server_address = result[1]

    if database_name != TEST_DATABASE_NAME:
        raise RuntimeError(
            "Connected to an unsafe database."
        )

    if server_address not in {
        "127.0.0.1",
        "::1"
    }:
        raise RuntimeError(
            "Connected to a non-local PostgreSQL server."
        )


# ==========================================
# CREATE TEST DATABASE TABLES
# ==========================================

@pytest.fixture(scope="session", autouse=True)
def setup_test_database():

    try:

        with test_engine.begin() as connection:

            verify_test_database(connection)

            Base.metadata.create_all(
                bind=connection
            )

        yield

    finally:

        test_engine.dispose()


# ==========================================
# RATE LIMIT ISOLATION
# ==========================================

@pytest.fixture(autouse=True)
def isolate_rate_limiter():

    if not limiter._storage.__class__.__module__.startswith(
        "limits.storage.memory"
    ):
        raise RuntimeError(
            "Tests require isolated in-memory rate limit storage."
        )

    previous_enabled = limiter.enabled

    limiter.reset()
    limiter.enabled = False

    try:

        yield

    finally:

        limiter.reset()
        limiter.enabled = previous_enabled


# ==========================================
# ENABLE RATE LIMITING FOR SECURITY TESTS
# ==========================================

@pytest.fixture
def enable_rate_limiting(isolate_rate_limiter):

    limiter.reset()
    limiter.enabled = True

    try:

        yield limiter

    finally:

        limiter.reset()
        limiter.enabled = False


# ==========================================
# CLEAN TEST DATA
# ==========================================

def clean_test_database():

    with test_engine.begin() as connection:

        verify_test_database(connection)

        connection.execute(
            text(
                "TRUNCATE TABLE "
                "activity_logs, "
                "job_applications, "
                "users "
                "RESTART IDENTITY"
            )
        )


# ==========================================
# DATABASE SESSION FIXTURE
# ==========================================

@pytest.fixture
def db_session(setup_test_database):

    clean_test_database()

    session = TestingSessionLocal()

    try:

        yield session

    finally:

        session.rollback()
        session.close()

        clean_test_database()


# ==========================================
# FASTAPI TEST CLIENT
# ==========================================

@pytest.fixture
def client(db_session):

    def override_get_db():

        db = TestingSessionLocal()

        try:

            yield db

        finally:

            db.close()

    previous_overrides = app.dependency_overrides.copy()

    app.dependency_overrides[get_db] = override_get_db

    try:

        with TestClient(app) as test_client:

            yield test_client

    finally:

        app.dependency_overrides.clear()

        app.dependency_overrides.update(
            previous_overrides
        )


# ==========================================
# RATE LIMITED TEST CLIENT
# ==========================================

@pytest.fixture
def rate_limited_client(
    client,
    enable_rate_limiting
):

    return client


# ==========================================
# SAMPLE TEST USER
# ==========================================

@pytest.fixture
def test_user():

    return {
        "name": "Test User",
        "email": "testuser@example.com",
        "password": "TestPassword123"
    }


# ==========================================
# REGISTERED USER FIXTURE
# ==========================================

@pytest.fixture
def registered_user(client, test_user):

    response = client.post(
        "/register",
        json=test_user
    )

    assert response.status_code in (200, 201), response.text

    return response.json()


# ==========================================
# AUTHENTICATION TOKEN FIXTURE
# ==========================================

@pytest.fixture
def auth_token(client, test_user, registered_user):

    response = client.post(
        "/login",
        json={
            "email": test_user["email"],
            "password": test_user["password"]
        }
    )

    assert response.status_code == 200, response.text

    return response.json()["access_token"]


# ==========================================
# AUTHORIZATION HEADERS
# ==========================================

@pytest.fixture
def auth_headers(auth_token):

    return {
        "Authorization": f"Bearer {auth_token}"
    }


# ==========================================
# SAMPLE JOB APPLICATION
# ==========================================

@pytest.fixture
def sample_application():

    return {
        "company_name": "Google",
        "job_title": "Data Analyst",
        "location": "Bengaluru",
        "salary": "8 LPA",
        "status": "Applied",
        "applied_date": "2026-12-30",
        "interview_date": None,
        "job_url": "https://careers.google.com",
        "notes": "Automated test application"
    }


# ==========================================
# CREATED APPLICATION FIXTURE
# ==========================================

@pytest.fixture
def created_application(
    client,
    auth_headers,
    sample_application
):

    response = client.post(
        "/applications",
        json=sample_application,
        headers=auth_headers
    )

    assert response.status_code in (200, 201), response.text

    return response.json()