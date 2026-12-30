from sqlalchemy import (
    Column, Integer, String, Text,
    Date, DateTime, ForeignKey, func
)
from sqlalchemy.orm import relationship

from database import Base


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    email = Column(String(255), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    applications = relationship(
        "JobApplication",
        back_populates="user",
        cascade="all, delete-orphan"
    )

    activity_logs = relationship(
        "ActivityLog",
        back_populates="user",
        cascade="all, delete-orphan"
    )


class JobApplication(Base):
    __tablename__ = "job_applications"

    id = Column(Integer, primary_key=True, index=True)

    user_id = Column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False
    )

    company_name = Column(String(150), nullable=False)
    job_title = Column(String(150), nullable=False)
    location = Column(String(150))
    salary = Column(String(100))
    status = Column(String(30), default="Applied", nullable=False)
    applied_date = Column(Date, nullable=False)
    interview_date = Column(DateTime(timezone=True))
    job_url = Column(Text)
    notes = Column(Text)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    user = relationship(
        "User",
        back_populates="applications"
    )

    activity_logs = relationship(
        "ActivityLog",
        back_populates="application",
        passive_deletes=True
    )


class ActivityLog(Base):
    __tablename__ = "activity_logs"

    id = Column(
        Integer,
        primary_key=True,
        index=True
    )

    user_id = Column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    application_id = Column(
        Integer,
        ForeignKey("job_applications.id", ondelete="SET NULL"),
        nullable=True,
        index=True
    )

    action = Column(
        String(50),
        nullable=False
    )

    company_name = Column(
        String(150),
        nullable=False
    )

    job_title = Column(
        String(150),
        nullable=False
    )

    old_status = Column(String(30), nullable=True)

    new_status = Column(String(30), nullable=True)

    description = Column(Text, nullable=False)

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
        index=True
    )

    user = relationship(
        "User",
        back_populates="activity_logs"
    )

    application = relationship(
        "JobApplication",
        back_populates="activity_logs"
    )