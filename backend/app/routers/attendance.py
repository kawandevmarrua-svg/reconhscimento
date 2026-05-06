import uuid
from datetime import date

from fastapi import APIRouter, Depends, Query
from sqlalchemy import and_, select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_current_user, require_manager
from app.database import get_db
from app.models.attendance import AttendanceLog
from app.models.employee import Employee
from app.models.user import User
from app.schemas.attendance import (
    AttendanceListResponse,
    AttendanceLogResponse,
    DashboardStats,
    ManualAttendanceCreate,
)
from app.services.attendance_service import AttendanceService

router = APIRouter(prefix="/attendance", tags=["Attendance"])


@router.get("/stats", response_model=DashboardStats, summary="Get dashboard stats for today")
async def get_stats(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return await AttendanceService.get_dashboard_stats(db, current_user.company_id)


@router.get("", response_model=AttendanceListResponse, summary="List attendance records")
async def list_attendance(
    employee_id: uuid.UUID | None = Query(None),
    start_date: date | None = Query(None),
    end_date: date | None = Query(None),
    type: str | None = Query(None, pattern="^(entry|exit)$"),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    from datetime import datetime, timezone

    conditions = [AttendanceLog.company_id == current_user.company_id]
    if employee_id:
        conditions.append(AttendanceLog.employee_id == employee_id)
    if type:
        conditions.append(AttendanceLog.type == type)
    if start_date:
        conditions.append(
            AttendanceLog.logged_at >= datetime.combine(start_date, datetime.min.time()).replace(tzinfo=timezone.utc)
        )
    if end_date:
        conditions.append(
            AttendanceLog.logged_at <= datetime.combine(end_date, datetime.max.time()).replace(tzinfo=timezone.utc)
        )

    count_result = await db.execute(
        select(func.count(AttendanceLog.id)).where(and_(*conditions))
    )
    total = count_result.scalar_one()

    result = await db.execute(
        select(AttendanceLog, Employee.name.label("emp_name"))
        .join(Employee, AttendanceLog.employee_id == Employee.id)
        .where(and_(*conditions))
        .order_by(AttendanceLog.logged_at.desc())
        .offset(skip)
        .limit(limit)
    )

    items = []
    for log, emp_name in result.all():
        items.append(AttendanceLogResponse(
            id=log.id,
            employee_id=log.employee_id,
            employee_name=emp_name,
            company_id=log.company_id,
            camera_id=log.camera_id,
            type=log.type,
            confidence=log.confidence,
            snapshot_url=log.snapshot_url,
            is_manual=log.is_manual,
            notes=log.notes,
            logged_at=log.logged_at,
        ))

    return AttendanceListResponse(total=total, items=items)


@router.post("/manual", response_model=AttendanceLogResponse, status_code=201, summary="Manual attendance entry")
async def manual_attendance(
    body: ManualAttendanceCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_manager),
):
    log = await AttendanceService.log(
        db=db,
        employee_id=body.employee_id,
        company_id=current_user.company_id,
        attendance_type=body.type,
        confidence=1.0,
        is_manual=True,
        notes=body.notes,
    )
    emp_result = await db.execute(select(Employee).where(Employee.id == body.employee_id))
    emp = emp_result.scalar_one()

    return AttendanceLogResponse(
        id=log.id,
        employee_id=log.employee_id,
        employee_name=emp.name,
        company_id=log.company_id,
        camera_id=log.camera_id,
        type=log.type,
        confidence=log.confidence,
        snapshot_url=log.snapshot_url,
        is_manual=log.is_manual,
        notes=log.notes,
        logged_at=log.logged_at,
    )


@router.get("/hourly", summary="Get attendance count by hour for today")
async def attendance_by_hour(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    from datetime import datetime, timezone
    from sqlalchemy import extract

    today_start = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)

    result = await db.execute(
        select(
            extract("hour", AttendanceLog.logged_at).label("hour"),
            func.count(AttendanceLog.id).label("count"),
        )
        .where(
            and_(
                AttendanceLog.company_id == current_user.company_id,
                AttendanceLog.logged_at >= today_start,
                AttendanceLog.type == "entry",
            )
        )
        .group_by("hour")
        .order_by("hour")
    )

    return [{"hour": int(row.hour), "count": row.count} for row in result.all()]
