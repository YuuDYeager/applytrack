import os
import logging

from fastapi import (
    FastAPI,
    Depends,
    HTTPException,
    Response,
    Query,
    Path,
    Request
)

from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy import or_, func

from pydantic import BaseModel, ConfigDict
from dotenv import load_dotenv

from datetime import datetime, timezone

from slowapi import Limiter
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded

from database import get_db
from models import User, JobApplication, ActivityLog

from schemas import (
    UserCreate,
    UserResponse,
    UserLogin,
    Token,
    ApplicationCreate,
    ApplicationResponse,
    ApplicationUpdate,
    ApplicationStatus,
    DashboardStats,
    ActivityAction,
    ActivityResponse
)

from auth import (
    hash_password,
    verify_password,
    create_access_token,
    get_current_user
)


# ==========================================
# ENVIRONMENT CONFIGURATION
# ==========================================

load_dotenv()

logger = logging.getLogger("applytrack")

CORS_ORIGINS = [
    origin.strip()
    for origin in os.getenv(
        "CORS_ORIGINS",
        "http://localhost:5173,http://127.0.0.1:5173"
    ).split(",")
    if origin.strip()
]

if "*" in CORS_ORIGINS:
    raise RuntimeError(
        "Wildcard CORS origins are not permitted."
    )


# ==========================================
# RATE LIMIT CONFIGURATION
# ==========================================

RATE_LIMIT_ENABLED = (
    os.getenv("RATE_LIMIT_ENABLED", "true")
    .strip()
    .lower() == "true"
)

LOGIN_RATE_LIMIT = os.getenv(
    "LOGIN_RATE_LIMIT",
    "5/minute"
)

REGISTER_RATE_LIMIT = os.getenv(
    "REGISTER_RATE_LIMIT",
    "3/minute"
)

limiter = Limiter(
    key_func=get_remote_address,
    enabled=RATE_LIMIT_ENABLED,
    storage_uri=os.getenv(
        "RATE_LIMIT_STORAGE_URI",
        "memory://"
    ),
    headers_enabled=False
)


# ==========================================
# APPLICATION CONFIGURATION
# ==========================================

app = FastAPI(
    title="ApplyTrack API",
    description=(
        "A secure job application tracking platform "
        "with authentication, Kanban management, "
        "analytics and activity tracking."
    ),
    version="1.0.0",
    debug=False
)

app.state.limiter = limiter


# ==========================================
# RATE LIMIT ERROR HANDLER
# ==========================================

@app.exception_handler(RateLimitExceeded)
async def rate_limit_error_handler(
    request: Request,
    exc: RateLimitExceeded
):

    return JSONResponse(
        status_code=429,
        content={
            "detail": (
                "Too many requests. "
                "Please wait before trying again."
            )
        }
    )


# ==========================================
# CORS CONFIGURATION
# ==========================================

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=False,
    allow_methods=[
        "GET",
        "POST",
        "PUT",
        "PATCH",
        "DELETE",
        "OPTIONS"
    ],
    allow_headers=[
        "Authorization",
        "Content-Type"
    ]
)


# ==========================================
# SECURITY RESPONSE HEADERS
# ==========================================

@app.middleware("http")
async def add_security_headers(
    request: Request,
    call_next
):

    response = await call_next(request)

    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["Cache-Control"] = "no-store"

    return response


# ==========================================
# DATABASE ERROR HANDLER
# ==========================================

@app.exception_handler(SQLAlchemyError)
async def database_error_handler(
    request: Request,
    exc: SQLAlchemyError
):

    logger.error(
        "Database operation failed: %s",
        type(exc).__name__
    )

    return JSONResponse(
        status_code=500,
        content={
            "detail": (
                "A database error occurred. "
                "Please try again later."
            )
        }
    )


# ==========================================
# STATUS UPDATE SCHEMA
# ==========================================

class ApplicationStatusUpdate(BaseModel):

    status: ApplicationStatus

    model_config = ConfigDict(extra="forbid")


# ==========================================
# LOGIN TIMING PROTECTION
# ==========================================

DUMMY_PASSWORD_HASH = hash_password(
    "ApplyTrackDummyPasswordNotForLogin"
)


# ==========================================
# ACTIVITY LOGGING HELPER
# ==========================================

def log_activity(
    db: Session,
    application: JobApplication,
    action: ActivityAction,
    description: str,
    old_status: str | None = None,
    new_status: str | None = None
):

    activity = ActivityLog(
        user_id=application.user_id,
        application_id=application.id,
        action=action.value,
        company_name=application.company_name,
        job_title=application.job_title,
        old_status=old_status,
        new_status=new_status,
        description=description
    )

    db.add(activity)

    return activity


# ==========================================
# INTERVIEW DATE HELPERS
# ==========================================

def normalize_datetime(value: datetime | None):

    if value is None:
        return None

    if value.tzinfo is None or value.utcoffset() is None:

        raise HTTPException(
            status_code=422,
            detail=(
                "Interview date must include "
                "timezone information"
            )
        )

    return value.astimezone(timezone.utc)


def format_activity_date(value: datetime):

    return value.astimezone(timezone.utc).strftime(
        "%d %b %Y, %I:%M %p UTC"
    )


# ==========================================
# APPLICATION VALIDATION HELPER
# ==========================================

def validate_application_payload(payload: dict):

    for field in ["company_name", "job_title"]:

        value = payload[field].strip()

        if not value:

            raise HTTPException(
                status_code=422,
                detail=(
                    f"{field.replace('_', ' ').capitalize()} "
                    "cannot be empty"
                )
            )

        payload[field] = value

    optional_field_limits = {
        "location": 150,
        "salary": 100,
        "job_url": 2048,
        "notes": 10000
    }

    for field, max_length in optional_field_limits.items():

        value = payload.get(field)

        if value is not None:

            value = value.strip()

            if len(value) > max_length:

                raise HTTPException(
                    status_code=422,
                    detail=(
                        f"{field.replace('_', ' ').capitalize()} "
                        f"cannot exceed {max_length} characters"
                    )
                )

            payload[field] = value or None

    return payload


# ==========================================
# GENERAL ENDPOINTS
# ==========================================

@app.get("/")
def home():

    return {
        "message": "ApplyTrack Backend Running Successfully"
    }


@app.get("/health")
def health_check():

    return {"status": "healthy"}


# ==========================================
# USER REGISTRATION
# ==========================================

@app.post(
    "/register",
    response_model=UserResponse,
    status_code=201
)
@limiter.limit(REGISTER_RATE_LIMIT)
def register(
    request: Request,
    user: UserCreate,
    db: Session = Depends(get_db)
):

    email = user.email.lower().strip()
    name = user.name.strip()

    if len(name) < 2:

        raise HTTPException(
            status_code=422,
            detail="Name must contain at least 2 characters"
        )

    existing_user = db.query(User).filter(
        User.email == email
    ).first()

    if existing_user:

        raise HTTPException(
            status_code=409,
            detail="Email already registered"
        )

    new_user = User(
        name=name,
        email=email,
        hashed_password=hash_password(user.password)
    )

    db.add(new_user)

    try:

        db.commit()

    except IntegrityError as exc:

        db.rollback()

        if getattr(exc.orig, "pgcode", None) == "23505":

            raise HTTPException(
                status_code=409,
                detail="Email already registered"
            ) from None

        raise

    except Exception:

        db.rollback()
        raise

    db.refresh(new_user)

    return new_user


# ==========================================
# USER LOGIN
# ==========================================

@app.post("/login", response_model=Token)
@limiter.limit(LOGIN_RATE_LIMIT)
def login(
    request: Request,
    user: UserLogin,
    db: Session = Depends(get_db)
):

    db_user = db.query(User).filter(
        User.email == user.email.lower().strip()
    ).first()

    stored_hash = (
        db_user.hashed_password
        if db_user
        else DUMMY_PASSWORD_HASH
    )

    password_valid = verify_password(
        user.password,
        stored_hash
    )

    if not db_user or not password_valid:

        raise HTTPException(
            status_code=401,
            detail="Invalid email or password",
            headers={
                "WWW-Authenticate": "Bearer"
            }
        )

    access_token = create_access_token(
        data={"sub": str(db_user.id)}
    )

    return {
        "access_token": access_token,
        "token_type": "bearer"
    }


# ==========================================
# USER PROFILE
# ==========================================

@app.get("/me", response_model=UserResponse)
def get_profile(
    current_user: User = Depends(get_current_user)
):

    return current_user


# ==========================================
# CREATE JOB APPLICATION
# ==========================================

@app.post(
    "/applications",
    response_model=ApplicationResponse,
    status_code=201
)
def create_application(
    application: ApplicationCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    payload = validate_application_payload(
        application.model_dump()
    )

    payload["status"] = application.status.value

    payload["interview_date"] = normalize_datetime(
        application.interview_date
    )

    new_application = JobApplication(
        **payload,
        user_id=current_user.id
    )

    try:

        db.add(new_application)

        db.flush()

        log_activity(
            db=db,
            application=new_application,
            action=ActivityAction.CREATED,
            description=(
                f"Added a new application for "
                f"{new_application.job_title} at "
                f"{new_application.company_name}."
            ),
            new_status=new_application.status
        )

        if new_application.interview_date:

            log_activity(
                db=db,
                application=new_application,
                action=ActivityAction.INTERVIEW_SCHEDULED,
                description=(
                    f"Interview scheduled for "
                    f"{new_application.company_name} on "
                    f"{format_activity_date(new_application.interview_date)}."
                )
            )

        db.commit()

    except Exception:

        db.rollback()
        raise

    db.refresh(new_application)

    return new_application


# ==========================================
# GET ALL APPLICATIONS
# ==========================================

@app.get(
    "/applications",
    response_model=list[ApplicationResponse]
)
def get_applications(
    search: str | None = Query(
        default=None,
        max_length=150
    ),
    status: ApplicationStatus | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    query = db.query(JobApplication).filter(
        JobApplication.user_id == current_user.id
    )

    if search and search.strip():

        search_term = f"%{search.strip()}%"

        query = query.filter(
            or_(
                JobApplication.company_name.ilike(search_term),
                JobApplication.job_title.ilike(search_term),
                JobApplication.location.ilike(search_term)
            )
        )

    if status:

        query = query.filter(
            JobApplication.status == status.value
        )

    return query.order_by(
        JobApplication.created_at.desc(),
        JobApplication.id.desc()
    ).all()


# ==========================================
# GET INDIVIDUAL APPLICATION
# ==========================================

@app.get(
    "/applications/{application_id}",
    response_model=ApplicationResponse
)
def get_application(
    application_id: int = Path(
        ge=1,
        le=2147483647
    ),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    application = db.query(JobApplication).filter(
        JobApplication.id == application_id,
        JobApplication.user_id == current_user.id
    ).first()

    if not application:

        raise HTTPException(
            status_code=404,
            detail="Application not found"
        )

    return application


# ==========================================
# UPDATE JOB APPLICATION
# ==========================================

@app.put(
    "/applications/{application_id}",
    response_model=ApplicationResponse
)
def update_application(
    updated_data: ApplicationUpdate,
    application_id: int = Path(
        ge=1,
        le=2147483647
    ),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    application = db.query(JobApplication).filter(
        JobApplication.id == application_id,
        JobApplication.user_id == current_user.id
    ).with_for_update().first()

    if not application:

        raise HTTPException(
            status_code=404,
            detail="Application not found"
        )

    old_status = application.status

    old_interview_date = normalize_datetime(
        application.interview_date
    )

    payload = validate_application_payload(
        updated_data.model_dump()
    )

    payload["status"] = updated_data.status.value

    payload["interview_date"] = normalize_datetime(
        updated_data.interview_date
    )

    changed_fields = []

    for key, value in payload.items():

        if key not in ["status", "interview_date"]:

            if getattr(application, key) != value:

                changed_fields.append(key)

    new_status = payload["status"]

    new_interview_date = payload["interview_date"]

    try:

        for key, value in payload.items():

            setattr(application, key, value)

        # Record status changes

        if old_status != new_status:

            log_activity(
                db=db,
                application=application,
                action=ActivityAction.STATUS_CHANGED,
                description=(
                    f"Application status changed from "
                    f"{old_status} to {new_status}."
                ),
                old_status=old_status,
                new_status=new_status
            )

        # Record scheduled interview

        if (
            old_interview_date is None
            and new_interview_date is not None
        ):

            log_activity(
                db=db,
                application=application,
                action=ActivityAction.INTERVIEW_SCHEDULED,
                description=(
                    f"Interview scheduled for "
                    f"{format_activity_date(new_interview_date)}."
                )
            )

        # Record cancelled interview

        elif (
            old_interview_date is not None
            and new_interview_date is None
        ):

            log_activity(
                db=db,
                application=application,
                action=ActivityAction.INTERVIEW_CANCELLED,
                description=(
                    f"Removed the interview scheduled for "
                    f"{format_activity_date(old_interview_date)}."
                )
            )

        # Record rescheduled interview

        elif (
            old_interview_date is not None
            and new_interview_date is not None
            and old_interview_date != new_interview_date
        ):

            log_activity(
                db=db,
                application=application,
                action=ActivityAction.INTERVIEW_RESCHEDULED,
                description=(
                    f"Interview rescheduled from "
                    f"{format_activity_date(old_interview_date)} "
                    f"to "
                    f"{format_activity_date(new_interview_date)}."
                )
            )

        # Record other application changes

        if changed_fields:

            readable_fields = ", ".join(
                field.replace("_", " ")
                for field in changed_fields
            )

            log_activity(
                db=db,
                application=application,
                action=ActivityAction.UPDATED,
                description=(
                    f"Updated application details: "
                    f"{readable_fields}."
                )
            )

        db.commit()

    except Exception:

        db.rollback()
        raise

    db.refresh(application)

    return application


# ==========================================
# UPDATE APPLICATION STATUS ONLY
# ==========================================

@app.patch(
    "/applications/{application_id}/status",
    response_model=ApplicationResponse
)
def update_application_status(
    updated_data: ApplicationStatusUpdate,
    application_id: int = Path(
        ge=1,
        le=2147483647
    ),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    application = db.query(JobApplication).filter(
        JobApplication.id == application_id,
        JobApplication.user_id == current_user.id
    ).with_for_update().first()

    if not application:

        raise HTTPException(
            status_code=404,
            detail="Application not found"
        )

    old_status = application.status
    new_status = updated_data.status.value

    try:

        if old_status != new_status:

            application.status = new_status

            log_activity(
                db=db,
                application=application,
                action=ActivityAction.STATUS_CHANGED,
                description=(
                    f"Application status changed from "
                    f"{old_status} to {new_status}."
                ),
                old_status=old_status,
                new_status=new_status
            )

        db.commit()

    except Exception:

        db.rollback()
        raise

    db.refresh(application)

    return application


# ==========================================
# DELETE JOB APPLICATION
# ==========================================

@app.delete(
    "/applications/{application_id}",
    status_code=204
)
def delete_application(
    application_id: int = Path(
        ge=1,
        le=2147483647
    ),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    application = db.query(JobApplication).filter(
        JobApplication.id == application_id,
        JobApplication.user_id == current_user.id
    ).with_for_update().first()

    if not application:

        raise HTTPException(
            status_code=404,
            detail="Application not found"
        )

    try:

        activity = log_activity(
            db=db,
            application=application,
            action=ActivityAction.DELETED,
            description=(
                f"Deleted the application for "
                f"{application.job_title} at "
                f"{application.company_name}."
            ),
            old_status=application.status
        )

        activity.application_id = None

        db.flush()

        db.delete(application)

        db.commit()

    except Exception:

        db.rollback()
        raise

    return Response(status_code=204)


# ==========================================
# GET USER ACTIVITY TIMELINE
# ==========================================

@app.get(
    "/activities",
    response_model=list[ActivityResponse]
)
def get_activities(
    limit: int = Query(
        default=20,
        ge=1,
        le=100
    ),
    offset: int = Query(
        default=0,
        ge=0
    ),
    action: ActivityAction | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    query = db.query(ActivityLog).filter(
        ActivityLog.user_id == current_user.id
    )

    if action:

        query = query.filter(
            ActivityLog.action == action.value
        )

    return query.order_by(
        ActivityLog.created_at.desc(),
        ActivityLog.id.desc()
    ).offset(
        offset
    ).limit(
        limit
    ).all()


# ==========================================
# DASHBOARD STATISTICS
# ==========================================

@app.get(
    "/dashboard",
    response_model=DashboardStats
)
def get_dashboard(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    results = db.query(
        JobApplication.status,
        func.count(JobApplication.id)
    ).filter(
        JobApplication.user_id == current_user.id
    ).group_by(
        JobApplication.status
    ).all()

    counts = dict(results)

    total = sum(counts.values())

    offers = counts.get("Offer", 0)

    success_rate = round(
        (offers / total) * 100, 2
    ) if total > 0 else 0.0

    return {
        "total": total,
        "applied": counts.get("Applied", 0),
        "shortlisted": counts.get("Shortlisted", 0),
        "interview": counts.get("Interview", 0),
        "offer": offers,
        "rejected": counts.get("Rejected", 0),
        "withdrawn": counts.get("Withdrawn", 0),
        "success_rate": success_rate
    }