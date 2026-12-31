import os

from dotenv import load_dotenv

from sqlalchemy import create_engine, URL
from sqlalchemy.engine import make_url
from sqlalchemy.orm import sessionmaker, declarative_base


# ==========================================
# ENVIRONMENT CONFIGURATION
# ==========================================

load_dotenv()

CLOUD_DATABASE_URL = os.getenv(
    "DATABASE_URL", ""
).strip()


# ==========================================
# DATABASE CONFIGURATION
# ==========================================

if CLOUD_DATABASE_URL:

    # Cloud PostgreSQL database (Neon)

    if CLOUD_DATABASE_URL.startswith("postgres://"):

        CLOUD_DATABASE_URL = CLOUD_DATABASE_URL.replace(
            "postgres://",
            "postgresql://",
            1
        )

    DATABASE_URL = make_url(CLOUD_DATABASE_URL)

    if DATABASE_URL.get_backend_name() != "postgresql":

        raise RuntimeError(
            "Only PostgreSQL databases are supported."
        )

    DATABASE_URL = DATABASE_URL.set(
        drivername="postgresql+psycopg2"
    )

    DATABASE_URL = DATABASE_URL.update_query_dict({
        "sslmode": "require"
    })

else:

    # Local PostgreSQL database

    DATABASE_URL = URL.create(
        drivername="postgresql+psycopg2",
        username=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD"),
        host=os.getenv("DB_HOST", "localhost"),
        port=int(os.getenv("DB_PORT", "5432")),
        database=os.getenv("DB_NAME")
    )


# ==========================================
# DATABASE ENGINE
# ==========================================

engine = create_engine(
    DATABASE_URL,
    pool_pre_ping=True,
    pool_recycle=300,
    pool_size=5,
    max_overflow=5,
    connect_args={
        "connect_timeout": 10
    }
)


# ==========================================
# DATABASE SESSION
# ==========================================

SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine
)


# ==========================================
# DECLARATIVE BASE
# ==========================================

Base = declarative_base()


# ==========================================
# DATABASE DEPENDENCY
# ==========================================

def get_db():

    db = SessionLocal()

    try:
        yield db

    finally:
        db.close()