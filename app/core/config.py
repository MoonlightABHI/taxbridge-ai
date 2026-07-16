from __future__ import annotations

import os
from pathlib import Path


def _env(name: str, default: str) -> str:
    return os.getenv(name, default)


class Settings:
    app_name: str = _env("APP_NAME", "TaxBridge AI")
    app_env: str = _env("APP_ENV", "local")
    secret_key: str = _env("APP_SECRET_KEY", "dev-only-change-me")
    database_url: str = _env("DATABASE_URL", "sqlite:///./taxbridge.db")
    data_dir: Path = Path(_env("DATA_DIR", "./data"))
    file_encryption_key: str = _env("FILE_ENCRYPTION_KEY", "")
    session_cookie_name: str = _env("SESSION_COOKIE_NAME", "tb_session")
    session_max_age_seconds: int = int(_env("SESSION_MAX_AGE_SECONDS", "604800"))
    max_upload_mb: int = int(_env("MAX_UPLOAD_MB", "15"))


settings = Settings()
