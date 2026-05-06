"""
Report Service
==============
Generates Excel and PDF attendance reports.
"""

import io
from datetime import date, datetime, timedelta, timezone
from uuid import UUID

from sqlalchemy import and_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.attendance import AttendanceLog
from app.models.employee import Employee


async def fetch_attendance_for_period(
    db: AsyncSession,
    company_id: UUID,
    start_date: date,
    end_date: date,
    employee_id: UUID | None = None,
) -> list[dict]:
    """Fetch attendance records for a date range, optionally filtered by employee."""
    start_dt = datetime.combine(start_date, datetime.min.time()).replace(tzinfo=timezone.utc)
    end_dt = datetime.combine(end_date, datetime.max.time()).replace(tzinfo=timezone.utc)

    conditions = [
        AttendanceLog.company_id == company_id,
        AttendanceLog.logged_at >= start_dt,
        AttendanceLog.logged_at <= end_dt,
    ]
    if employee_id:
        conditions.append(AttendanceLog.employee_id == employee_id)

    result = await db.execute(
        select(AttendanceLog, Employee.name.label("employee_name"))
        .join(Employee, AttendanceLog.employee_id == Employee.id)
        .where(and_(*conditions))
        .order_by(AttendanceLog.logged_at)
    )

    rows = []
    for log, emp_name in result.all():
        rows.append({
            "id": str(log.id),
            "employee_id": str(log.employee_id),
            "employee_name": emp_name,
            "type": log.type,
            "confidence": round(log.confidence * 100, 1),
            "is_manual": log.is_manual,
            "notes": log.notes or "",
            "logged_at": log.logged_at.strftime("%Y-%m-%d %H:%M:%S"),
        })
    return rows


async def generate_excel_report(
    db: AsyncSession,
    company_id: UUID,
    start_date: date,
    end_date: date,
    employee_id: UUID | None = None,
) -> bytes:
    """Generate an Excel (.xlsx) attendance report and return as bytes."""
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill

    rows = await fetch_attendance_for_period(db, company_id, start_date, end_date, employee_id)

    wb = Workbook()
    ws = wb.active
    ws.title = "Registro de Presença"

    # Header styling
    header_fill = PatternFill("solid", fgColor="1E293B")
    header_font = Font(bold=True, color="FFFFFF")

    headers = ["Data/Hora", "Funcionário", "Tipo", "Confiança (%)", "Manual", "Observações"]
    for col, header in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col, value=header)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center")

    # Data rows
    for row_idx, row in enumerate(rows, 2):
        ws.cell(row=row_idx, column=1, value=row["logged_at"])
        ws.cell(row=row_idx, column=2, value=row["employee_name"])
        ws.cell(row=row_idx, column=3, value="Entrada" if row["type"] == "entry" else "Saída")
        ws.cell(row=row_idx, column=4, value=row["confidence"])
        ws.cell(row=row_idx, column=5, value="Sim" if row["is_manual"] else "Não")
        ws.cell(row=row_idx, column=6, value=row["notes"])

    # Auto-width
    for col in ws.columns:
        max_len = max(len(str(cell.value or "")) for cell in col)
        ws.column_dimensions[col[0].column_letter].width = max(12, max_len + 2)

    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    return buf.read()


async def generate_pdf_report(
    db: AsyncSession,
    company_id: UUID,
    start_date: date,
    end_date: date,
    employee_id: UUID | None = None,
) -> bytes:
    """Generate a PDF attendance report and return as bytes."""
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4, landscape
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.lib.units import cm
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

    rows = await fetch_attendance_for_period(db, company_id, start_date, end_date, employee_id)

    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=landscape(A4), leftMargin=1 * cm, rightMargin=1 * cm)
    styles = getSampleStyleSheet()
    elements = []

    # Title
    title = Paragraph(
        f"<b>Registro de Presença</b><br/>{start_date} a {end_date}",
        styles["Title"],
    )
    elements.append(title)
    elements.append(Spacer(1, 0.5 * cm))

    # Table data
    table_data = [["Data/Hora", "Funcionário", "Tipo", "Confiança", "Manual"]]
    for row in rows:
        table_data.append([
            row["logged_at"],
            row["employee_name"],
            "Entrada" if row["type"] == "entry" else "Saída",
            f"{row['confidence']}%",
            "Sim" if row["is_manual"] else "Não",
        ])

    table = Table(table_data, colWidths=[4 * cm, 6 * cm, 3 * cm, 3 * cm, 2.5 * cm])
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1E293B")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
    ]))
    elements.append(table)

    doc.build(elements)
    buf.seek(0)
    return buf.read()
