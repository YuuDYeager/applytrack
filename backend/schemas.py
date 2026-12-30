from pydantic import BaseModel, EmailStr, Field, ConfigDict
from datetime import datetime
from datetime import date
from enum import Enum


class UserCreate(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    email: EmailStr = Field(max_length=255)
    password: str = Field(min_length=8, max_length=128)


class UserResponse(BaseModel):
    id: int
    name: str
    email: EmailStr
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class Token(BaseModel):
    access_token: str
    token_type: str


class ApplicationStatus(str, Enum):
    APPLIED = "Applied"
    SHORTLISTED = "Shortlisted"
    INTERVIEW = "Interview"
    OFFER = "Offer"
    REJECTED = "Rejected"
    WITHDRAWN = "Withdrawn"


class ApplicationCreate(BaseModel):
    company_name: str = Field(min_length=1, max_length=100)
    job_title: str = Field(min_length=1, max_length=100)
    location: str | None = None
    salary: str | None = None
    status: ApplicationStatus = ApplicationStatus.APPLIED
    applied_date: date = Field(default_factory=date.today)
    interview_date: datetime | None = None
    job_url: str | None = None
    notes: str | None = None


class ApplicationResponse(ApplicationCreate):
    id: int
    user_id: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ApplicationUpdate(ApplicationCreate):
    pass


class DashboardStats(BaseModel):
    total: int
    applied: int
    shortlisted: int
    interview: int
    offer: int
    rejected: int
    withdrawn: int
    success_rate: float


# ==========================================
# ACTIVITY TIMELINE SCHEMAS
# ==========================================


class ActivityAction(str, Enum):
    CREATED = "CREATED"
    UPDATED = "UPDATED"
    STATUS_CHANGED = "STATUS_CHANGED"
    INTERVIEW_SCHEDULED = "INTERVIEW_SCHEDULED"
    INTERVIEW_RESCHEDULED = "INTERVIEW_RESCHEDULED"
    INTERVIEW_CANCELLED = "INTERVIEW_CANCELLED"
    DELETED = "DELETED"


class ActivityResponse(BaseModel):
    id: int
    application_id: int | None
    action: ActivityAction
    company_name: str
    job_title: str
    old_status: ApplicationStatus | None = None
    new_status: ApplicationStatus | None = None
    description: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)