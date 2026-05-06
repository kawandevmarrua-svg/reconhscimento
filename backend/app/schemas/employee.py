from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, EmailStr


class WorkSchedule(BaseModel):
    start: str = "09:00"
    end: str = "18:00"
    days: list[int] = [1, 2, 3, 4, 5]


class EmployeeCreate(BaseModel):
    name: str
    email: EmailStr | None = None
    badge_number: str | None = None
    department: str | None = None
    position: str | None = None
    work_schedule: WorkSchedule | None = None
    status: str = "active"


class EmployeeUpdate(BaseModel):
    name: str | None = None
    email: EmailStr | None = None
    badge_number: str | None = None
    department: str | None = None
    position: str | None = None
    work_schedule: WorkSchedule | None = None
    status: str | None = None


class EmployeeResponse(BaseModel):
    id: UUID
    company_id: UUID
    name: str
    email: str | None
    badge_number: str | None
    department: str | None
    position: str | None
    work_schedule: dict[str, Any] | None
    status: str
    photo_url: str | None
    created_at: datetime
    embedding_count: int = 0

    model_config = {"from_attributes": True}


class EmployeeListResponse(BaseModel):
    total: int
    items: list[EmployeeResponse]
