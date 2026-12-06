from pydantic_settings import BaseSettings, SettingsConfigDict
class Settings(BaseSettings):
    app_name: str = "CloudPilot API"
    app_env: str = "development"
    api_v1_prefix: str = "/api/v1"
    database_url: str = "sqlite:///./cloudpilot.db"
    jwt_secret_key: str = "replace-this-secret"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60
    cors_origins: str = "http://localhost:5173"
    github_token: str = ""
    github_api_base: str = "https://api.github.com"
    seed_demo_user: bool | None = None  # default: on in development, off elsewhere
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    @property
    def sqlalchemy_url(self) -> str:
        """Normalise provider URLs (postgres://, postgresql://) to the installed psycopg v3 driver."""
        url = self.database_url
        for prefix in ("postgres://", "postgresql://"):
            if url.startswith(prefix):
                return "postgresql+psycopg://" + url[len(prefix):]
        return url

    @property
    def should_seed_demo_user(self) -> bool:
        return self.app_env == "development" if self.seed_demo_user is None else self.seed_demo_user

    @property
    def allowed_origins(self) -> list[str]:
        return [x.strip() for x in self.cors_origins.split(",") if x.strip()]
settings = Settings()
