"""
Attendance Service
==================
Handles creating attendance records, deduplication, and dashboard stats.
"""

import logging
from datetime import date, datetime, timedelta, timezone
from uuid import UUID

from sqlalchemy import and_, func, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.models.attendance import AttendanceLog
from app.models.employee import Employee
from app.schemas.attendance import DashboardStats

logger = logging.getLogger(__name__)
settings = get_settings()


class AttendanceService:

    @staticmethod
    async def can_log(
        db: AsyncSession,
        employee_id: UUID,
        company_id: UUID,
    ) -> tuple[bool, str]:
        """
        Returns (True, attendance_type) if a new record should be created,
        or (False, reason) if within the deduplication window.

        Logic: if last record was an entry → next is exit, and vice versa.
        Suppress if same type within DUPLICATE_WINDOW_MINUTES.
        """
        window_start = datetime.now(timezone.utc) - timedelta(minutes=settings.duplicate_window_minutes)

        # Find last attendance record for this employee today
        result = await db.execute(
            select(AttendanceLog)
            .where(
                and_(
                    AttendanceLog.employee_id == employee_id,
                    AttendanceLog.company_id == company_id,
                    AttendanceLog.logged_at >= datetime.now(timezone.utc).replace(hour=0, minute=0, second=0),
                )
            )
            .order_by(AttendanceLog.logged_at.desc())
            .limit(1)
        )
        last_log = result.scalar_one_or_none()

        if last_log is None:
            # First record of the day = entry
            return True, "entry"

        # Determine next expected type
        next_type = "exit" if last_log.type == "entry" else "entry"

        # Suppress if last record of the SAME type was within dedup window
        if last_log.type == next_type and last_log.logged_at >= window_start:
            return False, f"Duplicate suppressed — last {last_log.type} was {last_log.logged_at.strftime('%H:%M:%S')}"

        # Also suppress if last record (any type) was within window
        if last_log.logged_at >= window_start:
            return False, f"Too soon after last record ({last_log.logged_at.strftime('%H:%M:%S')})"

        return True, next_type

    @staticmethod
    async def log(
        db: AsyncSession,
        employee_id: UUID,
        company_id: UUID,
        attendance_type: str,
        confidence: float,
        camera_id: UUID | None = None,
        snapshot_url: str | None = None,
        is_manual: bool = False,
        notes: str | None = None,
    ) -> AttendanceLog:
        record = AttendanceLog(
            employee_id=employee_id,
            company_id=company_id,
            camera_id=camera_id,
            type=attendance_type,
            confidence=confidence,
            snapshot_url=snapshot_url,
            is_manual=is_manual,
            notes=notes,
        )
        db.add(record)
        await db.commit()
        await db.refresh(record)
        return record

    @staticmethod
    async def get_dashboard_stats(db: AsyncSession, company_id: UUID) -> DashboardStats:
        today = date.today()
        today_start = datetime.combine(today, datetime.min.time()).replace(tzinfo=timezone.utc)

        # Total active employees
        total_result = await db.execute(
            select(func.count(Employee.id)).where(
                and_(Employee.company_id == company_id, Employee.status == "active")
            )
        )
        total_employees = total_result.scalar_one()

        # Employees who have at least one attendance record today
        present_result = await db.execute(
            select(func.count(func.distinct(AttendanceLog.employee_id))).where(
                and_(
                    AttendanceLog.company_id == company_id,
                    AttendanceLog.logged_at >= today_start,
                )
            )
        )
        present_today = present_result.scalar_one()

        # Entries and exits today
        entries_result = await db.execute(
            select(func.count(AttendanceLog.id)).where(
                and_(
                    AttendanceLog.company_id == company_id,
                    AttendanceLog.type == "entry",
                    AttendanceLog.logged_at >= today_start,
                )
            )
        )
        entries_today = entries_result.scalar_one()

        exits_result = await db.execute(
            select(func.count(AttendanceLog.id)).where(
                and_(
                    AttendanceLog.company_id == company_id,
                    AttendanceLog.type == "exit",
                    AttendanceLog.logged_at >= today_start,
                )
            )
        )
        exits_today = exits_result.scalar_one()

        # Late employees: first entry after 09:30 (configurable per employee in future)
        late_threshold = today_start.replace(hour=9, minute=30)
        late_result = await db.execute(
            text("""
                SELECT COUNT(DISTINCT al.employee_id)
                FROM attendance_logs al
                WHERE al.company_id = :company_id
                  AND al.type = 'entry'
                  AND al.logged_at >= :today_start
                  AND al.logged_at > :late_threshold
                  AND al.employee_id NOT IN (
                      SELECT DISTINCT employee_id
                      FROM attendance_logs
                      WHERE company_id = :company_id
                        AND type = 'entry'
                        AND logged_at >= :today_start
                        AND logged_at <= :late_threshold
                  )
            """),
            {
                "company_id": str(company_id),
                "today_start": today_start,
                "late_threshold": late_threshold,
            },
        )
        late_today = late_result.scalar_one() or 0

        absent_today = max(0, total_employees - present_today)

        return DashboardStats(
            total_employees=total_employees,
            present_today=present_today,
            absent_today=absent_today,
            late_today=late_today,
            entries_today=entries_today,
            exits_today=exits_today,
        )
