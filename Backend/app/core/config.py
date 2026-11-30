from pydantic_settings import BaseSettings, SettingsConfigDict
from pathlib import Path

ENV_FILE = Path(__file__).parent.parent.parent / ".env"
class Settings(BaseSettings):
    """Application settings loaded from environment variables / .env file."""

    database_url: str
    supabase_url: str

    share_token_secret: str

    # Comma-separated emails allowed to change the course catalog through the
    # API. Empty means nobody: the catalog is loaded by the seed scripts.
    admin_emails: str = ""

    # Comma-separated deployed frontend URLs allowed by CORS, e.g.
    # "https://degreemap.example.app". Localhost is always allowed.
    frontend_origins: str = ""

    model_config = SettingsConfigDict(env_file=ENV_FILE)


settings = Settings()