from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # App
    app_name: str = "Facial Attendance System"
    environment: str = "development"
    debug: bool = False

    # Database
    database_url: str = "postgresql+asyncpg://attendance_user:attendance_pass@localhost:5432/attendance_db"

    # Redis
    redis_url: str = "redis://localhost:6379/0"

    # JWT
    secret_key: str = "change-this-in-production"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 60

    # CORS
    cors_origins: str = "http://localhost:3000"

    @property
    def cors_origins_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",")]

    # Face recognition
    face_threshold: float = 0.55   # cosine similarity; raise to be stricter
    insightface_model: str = "buffalo_l"

    # Attendance deduplication window (minutes)
    duplicate_window_minutes: int = 5

    # File uploads
    upload_dir: str = "uploads"
    max_upload_size_mb: int = 10


@lru_cache
def get_settings() -> Settings:
    return Settings()
