import uuid
from datetime import datetime

from sqlalchemy import DateTime, Enum, ForeignKey, JSON, String, Text, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Employee(Base):
    __tablename__ = "employees"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("companies.id", ondelete="CASCADE"), nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    email: Mapped[str | None] = mapped_column(String(255))
    badge_number: Mapped[str | None] = mapped_column(String(50))
    department: Mapped[str | None] = mapped_column(String(100))
    position: Mapped[str | None] = mapped_column(String(100))
    work_schedule: Mapped[dict | None] = mapped_column(JSON, default=lambda: {"start": "09:00", "end": "18:00", "days": [1, 2, 3, 4, 5]})
    status: Mapped[str] = mapped_column(
        Enum("active", "inactive", "suspended", name="employee_status"),
        default="active",
        nullable=False,
    )
    photo_url: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    company: Mapped["Company"] = relationship("Company", back_populates="employees")
    embeddings: Mapped[list["FaceEmbedding"]] = relationship("FaceEmbedding", back_populates="employee", lazy="select", cascade="all, delete-orphan")
    attendance_logs: Mapped[list["AttendanceLog"]] = relationship("AttendanceLog", back_populates="employee", lazy="select")
