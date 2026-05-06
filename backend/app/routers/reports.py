from datetime import date
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from fastapi.responses import Response
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_current_user
from app.database import get_db
from app.models.user import User
from app.services.report_service import generate_excel_report, generate_pdf_report

router = APIRouter(prefix="/reports", tags=["Reports"])


@router.get("/excel", summary="Export attendance as Excel (.xlsx)")
async def export_excel(
    start_date: date = Query(...),
    end_date: date = Query(...),
    employee_id: UUID | None = Query(None),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    xlsx = await generate_excel_report(
        db=db,
        company_id=current_user.company_id,
        start_date=start_date,
        end_date=end_date,
        employee_id=employee_id,
    )
    filename = f"presenca_{start_date}_{end_date}.xlsx"
    return Response(
        content=xlsx,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get("/pdf", summary="Export attendance as PDF")
async def export_pdf(
    start_date: date = Query(...),
    end_date: date = Query(...),
    employee_id: UUID | None = Query(None),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    pdf = await generate_pdf_report(
        db=db,
        company_id=current_user.company_id,
        start_date=start_date,
        end_date=end_date,
        employee_id=employee_id,
    )
    filename = f"presenca_{start_date}_{end_date}.pdf"
    return Response(
        content=pdf,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
