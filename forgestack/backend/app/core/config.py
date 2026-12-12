from pathlib import Path
from zoneinfo import ZoneInfo

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import URL

# backend/app/core/config.py -> forgestack/seed (in Docker: /app/app/core -> /seed)
DEFAULT_SEED_PATH = Path(__file__).resolve().parents[3] / "seed" / "curriculum_seed.json"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    APP_TIMEZONE: str = "Asia/Jerusalem"
    APP_ACCESS_KEY: str = ""
    SESSION_SECRET: str = ""
    SESSION_MAX_AGE_SEC: int = 60 * 60 * 24 * 30

    POSTGRES_USER: str = "forgestack"
    POSTGRES_PASSWORD: str = ""
    POSTGRES_DB: str = "app_db"
    POSTGRES_HOST: str = "postgres"
    POSTGRES_PORT: int = 5432
    SANDBOX_DB_NAME: str = "sandbox_db"
    SANDBOX_DB_USER: str = "sandbox_user"
    SANDBOX_DB_PASSWORD: str = ""

    LLM_MOCK_MODE: bool = False
    DAILY_BUDGET_USD: float = 0.75

    SEED_PATH: Path = DEFAULT_SEED_PATH

    @model_validator(mode="after")
    def _validate(self) -> "Settings":
        ZoneInfo(self.APP_TIMEZONE)  # fail fast on an invalid timezone name
        weak_secret = len(self.SESSION_SECRET) < 32 or self.SESSION_SECRET.startswith("change-me")
        if self.APP_ACCESS_KEY and weak_secret:
            raise ValueError("APP_ACCESS_KEY is set: SESSION_SECRET must be a random value of >= 32 chars")
        return self

    @property
    def tz(self) -> ZoneInfo:
        return ZoneInfo(self.APP_TIMEZONE)

    @property
    def database_url(self) -> URL:
        return URL.create(
            "postgresql+asyncpg",
            username=self.POSTGRES_USER,
            password=self.POSTGRES_PASSWORD,
            host=self.POSTGRES_HOST,
            port=self.POSTGRES_PORT,
            database=self.POSTGRES_DB,
        )


settings = Settings()
