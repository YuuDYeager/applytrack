import pytest

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

from database import Base, DATABASE_URL, get_db
import models
from main import app, limiter


# ==========================================
# TEST DATABASE CONFIGURATION
# ==========================================

TEST_DATABASE_NAME = "applytrack_test"

TEST_DATABASE_URL = DATABASE_URL.set(
    database=TEST_DATABASE_NAME
)

if TEST_DATABASE_URL.database != "applytrack_test":
    raise RuntimeError(
        "Unsafe database configuration."
    )

if TEST_DATABASE_URL.database == DATABASE_URL.database:
    raise RuntimeError(
        "Test database cannot be the main database."
    )


test_engine = create_engine(
    TEST_DATABASE_URL,
    pool_pre_ping=True
)

TestingSessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=test_engine
)


# ==========================================
# CREATE TEST DATABASE TABLES
# ==========================================

@pytest.fixture(scope="session", autouse=True)
def setup_test_database():

    with test_engine.connect() as connection:

        database_name = connection.execute(
            text("SELECT current_database()")
        ).scalar_one()

        if database_name != TEST_DATABASE_NAME:
            raise RuntimeError(
                "Connected to an unsafe database."
            )

    Base.metadata.create_all(bind=test_engine)

    yield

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

        database_name = connection.execute(
            text("SELECT current_database()")
        ).scalar_one()

        if database_name != TEST_DATABASE_NAME:
            raise RuntimeError(
                "Database cleanup blocked."
            )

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