"""
Face Recognition Service
========================
Uses InsightFace buffalo_l (ArcFace) to produce 512-dim L2-normalized embeddings.
Similarity is computed via pgvector cosine distance: score = 1 - cosine_distance.
"""

import logging
from io import BytesIO
from pathlib import Path
from typing import Optional

import cv2
import numpy as np
from insightface.app import FaceAnalysis
from PIL import Image
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.models.embedding import FaceEmbedding
from app.models.employee import Employee

logger = logging.getLogger(__name__)
settings = get_settings()


class FaceRecognitionService:
    """Singleton service wrapping InsightFace FaceAnalysis."""

    _instance: Optional["FaceRecognitionService"] = None
    _app: Optional[FaceAnalysis] = None

    @classmethod
    def get_instance(cls) -> "FaceRecognitionService":
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    def _load_model(self) -> None:
        if self._app is not None:
            return
        logger.info("Loading InsightFace model '%s'…", settings.insightface_model)
        self._app = FaceAnalysis(
            name=settings.insightface_model,
            providers=["CPUExecutionProvider"],  # swap to CUDAExecutionProvider for GPU
        )
        # det_size=(640,640) balances accuracy and speed
        self._app.prepare(ctx_id=0, det_size=(640, 640))
        logger.info("InsightFace model loaded.")

    @property
    def app(self) -> FaceAnalysis:
        if self._app is None:
            self._load_model()
        return self._app

    # ──────────────────────────────────────────────────────────────────────────
    # Public helpers
    # ──────────────────────────────────────────────────────────────────────────

    def extract_embeddings_from_bytes(self, image_bytes: bytes) -> list[dict]:
        """
        Detect all faces in an image and return their embeddings + quality scores.

        Returns list of dicts: {"embedding": np.ndarray, "bbox": list, "det_score": float}
        """
        img = self._bytes_to_bgr(image_bytes)
        if img is None:
            return []

        faces = self.app.get(img)
        results = []
        for face in faces:
            emb = face.normed_embedding.astype(np.float32)
            results.append({
                "embedding": emb,
                "bbox": face.bbox.tolist(),
                "det_score": float(face.det_score),
            })
        return results

    def extract_primary_embedding(self, image_bytes: bytes) -> Optional[tuple[np.ndarray, float]]:
        """
        Extract embedding from the largest/best face in the image.
        Returns (embedding, quality_score) or None if no face found.
        """
        faces = self.extract_embeddings_from_bytes(image_bytes)
        if not faces:
            return None
        # Pick face with highest detection confidence
        best = max(faces, key=lambda f: f["det_score"])
        return best["embedding"], best["det_score"]

    # ──────────────────────────────────────────────────────────────────────────
    # Database operations
    # ──────────────────────────────────────────────────────────────────────────

    async def save_embedding(
        self,
        db: AsyncSession,
        employee_id: str,
        company_id: str,
        embedding: np.ndarray,
        quality_score: float,
        source_image: str = "",
    ) -> FaceEmbedding:
        """Persist a face embedding to PostgreSQL via pgvector."""
        record = FaceEmbedding(
            employee_id=employee_id,
            company_id=company_id,
            embedding=embedding.tolist(),
            quality_score=quality_score,
            source_image=source_image,
        )
        db.add(record)
        await db.commit()
        await db.refresh(record)
        return record

    async def find_best_match(
        self,
        db: AsyncSession,
        query_embedding: np.ndarray,
        company_id: str,
        threshold: Optional[float] = None,
    ) -> Optional[dict]:
        """
        Search pgvector for the most similar embedding within a company.

        Uses cosine distance: similarity = 1 - cosine_distance.
        Returns None if best similarity < threshold.
        """
        if threshold is None:
            threshold = settings.face_threshold

        emb_list = query_embedding.tolist()

        # pgvector cosine_distance is in [0, 2]; 1 - distance = similarity in [-1, 1]
        stmt = text("""
            SELECT
                fe.employee_id,
                fe.quality_score,
                1 - (fe.embedding <=> CAST(:embedding AS vector)) AS similarity
            FROM face_embeddings fe
            WHERE fe.company_id = CAST(:company_id AS uuid)
              AND fe.is_active = TRUE
            ORDER BY fe.embedding <=> CAST(:embedding AS vector)
            LIMIT 1
        """)

        result = await db.execute(
            stmt,
            {"embedding": str(emb_list), "company_id": str(company_id)},
        )
        row = result.fetchone()

        if row is None or row.similarity < threshold:
            return None

        # Load employee data
        emp_result = await db.execute(
            select(Employee).where(Employee.id == row.employee_id)
        )
        employee = emp_result.scalar_one_or_none()
        if employee is None:
            return None

        return {
            "employee": employee,
            "similarity": float(row.similarity),
            "confidence": float(row.similarity),
        }

    # ──────────────────────────────────────────────────────────────────────────
    # Utility
    # ──────────────────────────────────────────────────────────────────────────

    @staticmethod
    def _bytes_to_bgr(image_bytes: bytes) -> Optional[np.ndarray]:
        """Convert raw image bytes to BGR numpy array for OpenCV/InsightFace."""
        try:
            pil_img = Image.open(BytesIO(image_bytes)).convert("RGB")
            img = np.array(pil_img)
            return cv2.cvtColor(img, cv2.COLOR_RGB2BGR)
        except Exception as exc:
            logger.warning("Failed to decode image: %s", exc)
            return None

    @staticmethod
    def frame_to_bytes(frame: np.ndarray, format: str = ".jpg") -> bytes:
        """Encode OpenCV BGR frame to bytes."""
        _, buf = cv2.imencode(format, frame)
        return buf.tobytes()


# Module-level singleton accessor
def get_face_service() -> FaceRecognitionService:
    return FaceRecognitionService.get_instance()
