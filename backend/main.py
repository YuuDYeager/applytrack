from fastapi import FastAPI, Depends, HTTPException, Response
from fastapi.middleware.cors import CORSMiddleware

from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from sqlalchemy import or_, func

from database import get_db
from models import User, JobApplication

from schemas import (
    UserCreate,
    UserResponse,
    UserLogin,
    Token,
    ApplicationCreate,
    ApplicationResponse,
    ApplicationUpdate,
    ApplicationStatus,
    DashboardStats
)

from auth import (
    hash_password,
    verify_password,
    create_access_token,
    get_current_user
)


# ==========================================
# APPLICATION CONFIGURATION
# ==========================================

app = FastAPI(title="ApplyTrack API")


# CORS configuration for React frontend

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)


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
def register(
    user: UserCreate,
    db: Session = Depends(get_db)
):

    email = user.email.lower()

    existing_user = db.query(User).filter(
        User.email == email
    ).first()

    if existing_user:
        raise HTTPException(
            status_code=409,
            detail="Email already registered"
        )

    new_user = User(
        name=user.name,
        email=email,
        hashed_password=hash_password(user.password)
    )

    db.add(new_user)

    try:
        db.commit()

    except IntegrityError:
        db.rollback()

        raise HTTPException(
            status_code=409,
            detail="Email already registered"
        )

    db.refresh(new_user)

    return new_user


# ==========================================
# USER LOGIN
# ==========================================

@app.post("/login", response_model=Token)
def login(
    user: UserLogin,
    db: Session = Depends(get_db)
):

    db_user = db.query(User).filter(
        User.email == user.email.lower()
    ).first()

    if not db_user or not verify_password(
        user.password,
        db_user.hashed_password
    ):
        raise HTTPException(
            status_code=401,
            detail="Invalid email or password"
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

    new_application = JobApplication(
        **application.model_dump(),
        user_id=current_user.id
    )

    db.add(new_application)
    db.commit()
    db.refresh(new_application)

    return new_application


# ==========================================
# GET ALL APPLICATIONS WITH SEARCH AND FILTER
# ==========================================

@app.get(
    "/applications",
    response_model=list[ApplicationResponse]
)
def get_applications(
    search: str | None = None,
    status: ApplicationStatus | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    query = db.query(JobApplication).filter(
        JobApplication.user_id == current_user.id
    )

    if search:
        search_term = f"%{search}%"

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
        JobApplication.created_at.desc()
    ).all()


# ==========================================
# GET INDIVIDUAL APPLICATION
# ==========================================

@app.get(
    "/applications/{application_id}",
    response_model=ApplicationResponse
)
def get_application(
    application_id: int,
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
    application_id: int,
    updated_data: ApplicationUpdate,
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

    for key, value in updated_data.model_dump().items():
        setattr(application, key, value)

    db.commit()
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
    application_id: int,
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

    db.delete(application)
    db.commit()

    return Response(status_code=204)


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
