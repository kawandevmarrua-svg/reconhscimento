"""
Recognition Router
==================
POST /recognition/frame  — single-frame recognition (REST)
WS   /recognition/stream/{company_id} — real-time WebSocket stream
"""

import base64
import json
import logging
import uuid
from io import BytesIO

import cv2
import numpy as np
from fastapi import APIRouter, Depends, HTTPException, Query, WebSocket, WebSocketDisconnect
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.core.deps import get_current_user
from app.core.websocket_manager import ws_manager
from app.database import get_db, AsyncSessionLocal
from app.models.user import User
from app.schemas.recognition import RecognitionResult
from app.services.attendance_service import AttendanceService
from app.services.face_recognition import get_face_service
from app.services.liveness import LivenessDetector, check_single_frame_liveness

router = APIRouter(prefix="/recognition", tags=["Recognition"])
settings = get_settings()
logger = logging.getLogger(__name__)


@router.post("/frame", response_model=RecognitionResult, summary="Recognize face in a single image frame")
async def recognize_frame(
    image_b64: str = Query(..., description="Base64-encoded JPEG/PNG frame"),
    check_liveness: bool = Query(True),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Accepts a base64-encoded image frame, runs face recognition, and optionally
    records attendance if confidence >= threshold.
    """
    # Decode base64 image
    try:
        image_bytes = base64.b64decode(image_b64)
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid base64 image data")

    return await _process_frame(
        image_bytes=image_bytes,
        company_id=current_user.company_id,
        db=db,
        check_liveness=check_liveness,
    )


@router.post("/frame/upload", response_model=RecognitionResult, summary="Recognize face via file upload")
async def recognize_frame_upload(
    file: bytes = ...,
    check_liveness: bool = Query(False),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    from fastapi import File, UploadFile
    raise HTTPException(status_code=501, detail="Use POST /recognition/frame with base64 body")


@router.websocket("/stream/{company_id}")
async def recognition_stream(
    websocket: WebSocket,
    company_id: uuid.UUID,
    token: str = Query(..., description="JWT token for auth"),
):
    """
    WebSocket endpoint for real-time facial recognition.

    Client sends JSON messages:
      { "type": "frame", "data": "<base64-jpeg>" }
      { "type": "liveness_check", "data": "<base64-jpeg>" }
      { "type": "ping" }

    Server sends JSON messages:
      { "event": "recognition", "data": { RecognitionResult } }
      { "event": "liveness", "data": { LivenessResult } }
      { "event": "attendance", "data": { AttendanceLog } }
      { "event": "error", "data": { "message": "..." } }
    """
    # Validate token before accepting
    from app.core.security import decode_token
    try:
        token_data = decode_token(token)
        if str(company_id) != token_data.company_id:
            await websocket.close(code=4003, reason="Company mismatch")
            return
    except ValueError:
        await websocket.close(code=4001, reason="Invalid token")
        return

    await ws_manager.connect(websocket, company_id)
    liveness_detector = LivenessDetector(min_frames=15)

    try:
        async with AsyncSessionLocal() as db:
            while True:
                try:
                    raw = await websocket.receive_text()
                    msg = json.loads(raw)
                except Exception:
                    break

                msg_type = msg.get("type", "frame")

                if msg_type == "ping":
                    await websocket.send_text(json.dumps({"event": "pong"}))
                    continue

                if msg_type not in ("frame", "liveness_check"):
                    continue

                # Decode frame
                try:
                    image_bytes = base64.b64decode(msg["data"])
                except Exception:
                    await websocket.send_text(json.dumps({"event": "error", "data": {"message": "Invalid frame data"}}))
                    continue

                if msg_type == "liveness_check":
                    # Run liveness detection on this frame
                    nparr = np.frombuffer(image_bytes, np.uint8)
                    frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
                    if frame is not None:
                        frame_result = liveness_detector.process_frame(frame)
                        verdict = liveness_detector.check()
                        await websocket.send_text(json.dumps({
                            "event": "liveness",
                            "data": {**frame_result, **verdict},
                        }))
                    continue

                # Recognition frame
                result = await _process_frame(
                    image_bytes=image_bytes,
                    company_id=company_id,
                    db=db,
                    check_liveness=False,  # Liveness is done separately via liveness_check frames
                )

                result_dict = result.model_dump()
                # Serialize UUIDs
                for k, v in result_dict.items():
                    if isinstance(v, uuid.UUID):
                        result_dict[k] = str(v)

                await websocket.send_text(json.dumps({"event": "recognition", "data": result_dict}))

                # Broadcast attendance to dashboard
                if result.attendance_logged:
                    await ws_manager.broadcast_attendance(company_id, result_dict)

    except WebSocketDisconnect:
        pass
    finally:
        await ws_manager.disconnect(websocket, company_id)


# ─── shared recognition logic ─────────────────────────────────────────────────

async def _process_frame(
    image_bytes: bytes,
    company_id,
    db: AsyncSession,
    check_liveness: bool = False,
) -> RecognitionResult:
    face_svc = get_face_service()

    # Optional single-frame liveness check
    if check_liveness:
        nparr = np.frombuffer(image_bytes, np.uint8)
        frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        if frame is not None:
            liveness = check_single_frame_liveness(frame)
            if liveness.get("likely_photo"):
                return RecognitionResult(
                    recognized=False,
                    confidence=0.0,
                    message="Liveness check failed — static image detected",
                )

    # Extract face embedding
    result = face_svc.extract_primary_embedding(image_bytes)
    if result is None:
        return RecognitionResult(
            recognized=False,
            confidence=0.0,
            message="No face detected in frame",
        )

    embedding, quality = result

    # Search vector database
    match = await face_svc.find_best_match(
        db=db,
        query_embedding=embedding,
        company_id=str(company_id),
        threshold=settings.face_threshold,
    )

    if match is None:
        return RecognitionResult(
            recognized=False,
            confidence=0.0,
            message="Face not recognized (below threshold)",
        )

    employee = match["employee"]
    confidence = match["confidence"]

    # Check deduplication and log attendance
    can_log, log_type_or_reason = await AttendanceService.can_log(
        db=db,
        employee_id=employee.id,
        company_id=employee.company_id,
    )

    attendance_logged = False
    if can_log:
        await AttendanceService.log(
            db=db,
            employee_id=employee.id,
            company_id=employee.company_id,
            attendance_type=log_type_or_reason,
            confidence=confidence,
        )
        attendance_logged = True

    return RecognitionResult(
        recognized=True,
        employee_id=employee.id,
        employee_name=employee.name,
        department=employee.department,
        confidence=round(confidence, 4),
        attendance_logged=attendance_logged,
        attendance_type=log_type_or_reason if can_log else None,
        message=f"Recognized: {employee.name} ({round(confidence * 100, 1)}%)",
    )
