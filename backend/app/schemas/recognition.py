from uuid import UUID

from pydantic import BaseModel


class RecognitionResult(BaseModel):
    recognized: bool
    employee_id: UUID | None = None
    employee_name: str | None = None
    department: str | None = None
    confidence: float
    attendance_logged: bool = False
    attendance_type: str | None = None   # "entry" | "exit"
    message: str


class LivenessResult(BaseModel):
    is_live: bool
    blink_detected: bool
    movement_detected: bool
    score: float
    message: str
