from datetime import date, datetime
from uuid import UUID

from pydantic import BaseModel


class AttendanceLogResponse(BaseModel):
    id: UUID
    employee_id: UUID
    employee_name: str
    company_id: UUID
    camera_id: UUID | None
    type: str
    confidence: float
    snapshot_url: str | None
    is_manual: bool
    notes: str | None
    logged_at: datetime

    model_config = {"from_attributes": True}


class AttendanceListResponse(BaseModel):
    total: int
    items: list[AttendanceLogResponse]


class ManualAttendanceCreate(BaseModel):
    employee_id: UUID
    type: str   # "entry" | "exit"
    notes: str | None = None


class DashboardStats(BaseModel):
    total_employees: int
    present_today: int
    absent_today: int
    late_today: int
    entries_today: int
    exits_today: int


class AttendanceByHour(BaseModel):
    hour: int
    count: int


class DailyAttendanceSummary(BaseModel):
    date: date
    employee_id: UUID
    employee_name: str
    first_entry: datetime | None
    last_exit: datetime | None
    total_hours: float | None
    status: str   # present / absent / late / partial
