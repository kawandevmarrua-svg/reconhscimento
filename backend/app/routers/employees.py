import os
import uuid
from pathlib import Path

import aiofiles
from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from sqlalchemy import and_, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.core.deps import get_current_user, require_admin, require_manager
from app.database import get_db
from app.models.embedding import FaceEmbedding
from app.models.employee import Employee
from app.models.user import User
from app.schemas.employee import EmployeeCreate, EmployeeListResponse, EmployeeResponse, EmployeeUpdate
from app.services.face_recognition import get_face_service

router = APIRouter(prefix="/employees", tags=["Employees"])
settings = get_settings()


@router.get("", response_model=EmployeeListResponse, summary="List employees")
async def list_employees(
    search: str | None = Query(None),
    status: str | None = Query(None),
    department: str | None = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    conditions = [Employee.company_id == current_user.company_id]
    if search:
        conditions.append(Employee.name.ilike(f"%{search}%"))
    if status:
        conditions.append(Employee.status == status)
    if department:
        conditions.append(Employee.department == department)

    count_result = await db.execute(
        select(func.count(Employee.id)).where(and_(*conditions))
    )
    total = count_result.scalar_one()

    result = await db.execute(
        select(Employee).where(and_(*conditions)).offset(skip).limit(limit).order_by(Employee.name)
    )
    employees = result.scalars().all()

    items = []
    for emp in employees:
        emb_count_result = await db.execute(
            select(func.count(FaceEmbedding.id)).where(
                and_(FaceEmbedding.employee_id == emp.id, FaceEmbedding.is_active == True)
            )
        )
        items.append(EmployeeResponse(
            **{c.key: getattr(emp, c.key) for c in emp.__table__.columns},
            embedding_count=emb_count_result.scalar_one(),
        ))

    return EmployeeListResponse(total=total, items=items)


@router.post("", response_model=EmployeeResponse, status_code=201, summary="Create employee")
async def create_employee(
    body: EmployeeCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_manager),
):
    emp = Employee(
        company_id=current_user.company_id,
        **body.model_dump(exclude_none=True),
    )
    db.add(emp)
    await db.commit()
    await db.refresh(emp)
    return EmployeeResponse(**{c.key: getattr(emp, c.key) for c in emp.__table__.columns}, embedding_count=0)


@router.get("/{employee_id}", response_model=EmployeeResponse, summary="Get employee detail")
async def get_employee(
    employee_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    emp = await _get_or_404(db, employee_id, current_user.company_id)
    emb_count = (await db.execute(
        select(func.count(FaceEmbedding.id)).where(
            and_(FaceEmbedding.employee_id == emp.id, FaceEmbedding.is_active == True)
        )
    )).scalar_one()
    return EmployeeResponse(**{c.key: getattr(emp, c.key) for c in emp.__table__.columns}, embedding_count=emb_count)


@router.patch("/{employee_id}", response_model=EmployeeResponse, summary="Update employee")
async def update_employee(
    employee_id: uuid.UUID,
    body: EmployeeUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_manager),
):
    emp = await _get_or_404(db, employee_id, current_user.company_id)
    for field, value in body.model_dump(exclude_none=True).items():
        setattr(emp, field, value)
    await db.commit()
    await db.refresh(emp)
    return EmployeeResponse(**{c.key: getattr(emp, c.key) for c in emp.__table__.columns}, embedding_count=0)


@router.delete("/{employee_id}", status_code=204, summary="Delete employee")
async def delete_employee(
    employee_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    emp = await _get_or_404(db, employee_id, current_user.company_id)
    await db.delete(emp)
    await db.commit()


@router.post(
    "/{employee_id}/photos",
    status_code=201,
    summary="Upload facial photos and generate embeddings",
)
async def upload_photos(
    employee_id: uuid.UUID,
    files: list[UploadFile] = File(..., description="One or more face photos (JPG/PNG)"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_manager),
):
    """
    Upload 1–10 photos per employee. For each photo:
    1. Save to disk
    2. Extract ArcFace embedding via InsightFace
    3. Store embedding vector in PostgreSQL via pgvector
    """
    emp = await _get_or_404(db, employee_id, current_user.company_id)
    face_svc = get_face_service()

    upload_dir = Path(settings.upload_dir) / str(current_user.company_id) / str(employee_id)
    upload_dir.mkdir(parents=True, exist_ok=True)

    results = []
    for file in files[:10]:  # max 10 per call
        if file.content_type not in ("image/jpeg", "image/png", "image/webp"):
            results.append({"filename": file.filename, "status": "skipped", "reason": "unsupported type"})
            continue

        content = await file.read()
        if len(content) > settings.max_upload_size_mb * 1024 * 1024:
            results.append({"filename": file.filename, "status": "skipped", "reason": "file too large"})
            continue

        result = face_svc.extract_primary_embedding(content)
        if result is None:
            results.append({"filename": file.filename, "status": "failed", "reason": "no face detected"})
            continue

        embedding, quality = result

        # Save file
        filename = f"{uuid.uuid4()}{Path(file.filename).suffix}"
        dest = upload_dir / filename
        async with aiofiles.open(dest, "wb") as f:
            await f.write(content)

        # Save embedding
        emb_record = await face_svc.save_embedding(
            db=db,
            employee_id=emp.id,
            company_id=current_user.company_id,
            embedding=embedding,
            quality_score=quality,
            source_image=filename,
        )

        # Set first photo as profile photo
        if emp.photo_url is None:
            emp.photo_url = str(dest)
            await db.commit()

        results.append({
            "filename": file.filename,
            "status": "ok",
            "embedding_id": str(emb_record.id),
            "quality_score": round(quality, 3),
        })

    return {"employee_id": str(employee_id), "results": results}


@router.delete("/{employee_id}/embeddings", status_code=204, summary="Delete all face embeddings")
async def delete_embeddings(
    employee_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    emp = await _get_or_404(db, employee_id, current_user.company_id)
    result = await db.execute(
        select(FaceEmbedding).where(FaceEmbedding.employee_id == emp.id)
    )
    for emb in result.scalars().all():
        await db.delete(emb)
    await db.commit()


# ─── helper ──────────────────────────────────────────────────────────────────

async def _get_or_404(db: AsyncSession, employee_id: uuid.UUID, company_id) -> Employee:
    result = await db.execute(
        select(Employee).where(
            and_(Employee.id == employee_id, Employee.company_id == company_id)
        )
    )
    emp = result.scalar_one_or_none()
    if not emp:
        raise HTTPException(status_code=404, detail="Employee not found")
    return emp
