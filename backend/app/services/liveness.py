"""
Liveness Detection Service
===========================
Detects blink and head movement to prevent spoofing with photos/videos.
Uses MediaPipe Face Mesh for precise facial landmark tracking.

Integration flow:
1. Client sends a series of frames (via WebSocket or multi-frame upload).
2. LivenessDetector accumulates landmark history.
3. After enough frames, .check() returns LivenessResult.

For a single-frame REST endpoint we run a simplified heuristic.
"""

import logging
from collections import deque
from typing import Optional

import cv2
import numpy as np

logger = logging.getLogger(__name__)

# MediaPipe is optional — gracefully degrade if unavailable
try:
    import mediapipe as mp

    _mp_face_mesh = mp.solutions.face_mesh
    MEDIAPIPE_AVAILABLE = True
except ImportError:
    MEDIAPIPE_AVAILABLE = False
    logger.warning("MediaPipe not available — liveness detection disabled.")

# ─── MediaPipe landmark indices ───────────────────────────────────────────────
# Eye aspect ratio landmarks (EAR)
LEFT_EYE = [362, 385, 387, 263, 373, 380]
RIGHT_EYE = [33, 160, 158, 133, 153, 144]

# Nose tip for head movement
NOSE_TIP = 1
LEFT_CHEEK = 234
RIGHT_CHEEK = 454

EAR_BLINK_THRESHOLD = 0.21   # EAR below this = eye closed
MOVEMENT_THRESHOLD = 0.015   # normalized nose movement > this = movement
MIN_FRAMES_FOR_VERDICT = 10


def _eye_aspect_ratio(landmarks, eye_indices: list[int], img_w: int, img_h: int) -> float:
    """
    Compute Eye Aspect Ratio (EAR).
    EAR = (||p2-p6|| + ||p3-p5||) / (2 * ||p1-p4||)
    """
    pts = [
        np.array([landmarks[i].x * img_w, landmarks[i].y * img_h])
        for i in eye_indices
    ]
    A = np.linalg.norm(pts[1] - pts[5])
    B = np.linalg.norm(pts[2] - pts[4])
    C = np.linalg.norm(pts[0] - pts[3])
    return (A + B) / (2.0 * C + 1e-6)


class LivenessDetector:
    """
    Per-session liveness detector. Create one instance per WebSocket session
    or per recognition attempt, then call process_frame() for each frame.
    """

    def __init__(self, min_frames: int = MIN_FRAMES_FOR_VERDICT):
        self.min_frames = min_frames
        self._frame_count = 0
        self._blink_count = 0
        self._eye_open_last = True
        self._nose_positions: deque[tuple[float, float]] = deque(maxlen=30)
        self._movement_detected = False
        self._face_mesh = None

        if MEDIAPIPE_AVAILABLE:
            self._face_mesh = _mp_face_mesh.FaceMesh(
                max_num_faces=1,
                refine_landmarks=True,
                min_detection_confidence=0.5,
                min_tracking_confidence=0.5,
            )

    def process_frame(self, frame_bgr: np.ndarray) -> dict:
        """
        Process a single BGR frame and update internal liveness state.
        Returns per-frame debug info.
        """
        if not MEDIAPIPE_AVAILABLE or self._face_mesh is None:
            return {"liveness_supported": False}

        h, w = frame_bgr.shape[:2]
        rgb = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB)
        results = self._face_mesh.process(rgb)

        if not results.multi_face_landmarks:
            return {"face_detected": False}

        lm = results.multi_face_landmarks[0].landmark
        self._frame_count += 1

        # ── Blink detection via EAR ──────────────────────────────────────────
        left_ear = _eye_aspect_ratio(lm, LEFT_EYE, w, h)
        right_ear = _eye_aspect_ratio(lm, RIGHT_EYE, w, h)
        avg_ear = (left_ear + right_ear) / 2.0
        eye_closed = avg_ear < EAR_BLINK_THRESHOLD

        if self._eye_open_last and eye_closed:
            self._blink_count += 1
        self._eye_open_last = not eye_closed

        # ── Head movement via nose tip displacement ──────────────────────────
        nose_x = lm[NOSE_TIP].x
        nose_y = lm[NOSE_TIP].y
        self._nose_positions.append((nose_x, nose_y))

        if len(self._nose_positions) >= 5:
            positions = np.array(list(self._nose_positions))
            variance = np.std(positions, axis=0).mean()
            if variance > MOVEMENT_THRESHOLD:
                self._movement_detected = True

        return {
            "face_detected": True,
            "ear": round(avg_ear, 3),
            "blink_count": self._blink_count,
            "movement_detected": self._movement_detected,
        }

    def check(self) -> dict:
        """
        Return final liveness verdict after processing enough frames.
        is_live = at least 1 blink OR head movement detected.
        """
        if self._frame_count < self.min_frames:
            return {
                "is_live": False,
                "blink_detected": self._blink_count > 0,
                "movement_detected": self._movement_detected,
                "score": 0.0,
                "message": f"Need more frames ({self._frame_count}/{self.min_frames})",
            }

        blink_ok = self._blink_count >= 1
        move_ok = self._movement_detected
        is_live = blink_ok or move_ok

        score = 0.0
        if blink_ok:
            score += 0.6
        if move_ok:
            score += 0.4

        return {
            "is_live": is_live,
            "blink_detected": blink_ok,
            "movement_detected": move_ok,
            "score": round(score, 2),
            "message": "Live face detected" if is_live else "Liveness check failed — please blink or move",
        }

    def reset(self) -> None:
        self._frame_count = 0
        self._blink_count = 0
        self._eye_open_last = True
        self._nose_positions.clear()
        self._movement_detected = False


def check_single_frame_liveness(frame_bgr: np.ndarray) -> dict:
    """
    Lightweight single-frame liveness heuristic (texture analysis).
    Used as a fast pre-filter before the multi-frame check.
    High-frequency texture variance is low in printed photos.
    """
    gray = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2GRAY)
    # Laplacian variance — printed photos tend to be blurrier / lower variance
    variance = cv2.Laplacian(gray, cv2.CV_64F).var()
    # Color diversity (real faces have skin tone variation)
    hsv = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2HSV)
    sat_std = hsv[:, :, 1].std()

    score = min(1.0, (variance / 500) * 0.5 + (sat_std / 50) * 0.5)
    return {
        "laplacian_variance": round(float(variance), 2),
        "saturation_std": round(float(sat_std), 2),
        "texture_score": round(score, 3),
        "likely_photo": score < 0.3,
    }
