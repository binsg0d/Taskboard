from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="TASKBOARD_", env_file=".env")

    app_title: str = "TaskBoard"
    database_url: str = "postgresql+psycopg://taskboard:taskboard@127.0.0.1:5432/taskboard"
    database_echo: bool = False
    session_cookie_secure: bool = True
    session_ttl_minutes: int = 60 * 24


settings = Settings()
