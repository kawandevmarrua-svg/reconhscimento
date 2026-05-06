import uuid

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import and_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_current_user, require_admin, require_manager
from app.database import get_db
from app.models.camera import Camera
from app.models.user import User

router = APIRouter(prefix="/cameras", tags=["Cameras"])


class CameraCreate(BaseModel):
    name: str
    location: str | None = None
    stream_url: str | None = None
    status: str = "active"


class CameraResponse(BaseModel):
    id: uuid.UUID
    company_id: uuid.UUID
    name: str
    location: str | None
    stream_url: str | None
    status: str

    model_config = {"from_attributes": True}


@router.get("", response_model=list[CameraResponse])
async def list_cameras(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.execute(
        select(Camera).where(Camera.company_id == current_user.company_id)
    )
    return result.scalars().all()


@router.post("", response_model=CameraResponse, status_code=201)
async def create_camera(
    body: CameraCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_manager),
):
    cam = Camera(company_id=current_user.company_id, **body.model_dump())
    db.add(cam)
    await db.commit()
    await db.refresh(cam)
    return cam


@router.delete("/{camera_id}", status_code=204)
async def delete_camera(
    camera_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    result = await db.execute(
        select(Camera).where(and_(Camera.id == camera_id, Camera.company_id == current_user.company_id))
    )
    cam = result.scalar_one_or_none()
    if not cam:
        raise HTTPException(status_code=404, detail="Camera not found")
    await db.delete(cam)
    await db.commit()
