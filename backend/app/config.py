from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "Distributed Queue + Link Analytics"
    jwt_secret: str = "change-me-in-production"
    jwt_algorithm: str = "HS256"
    jwt_access_token_minutes: int = 30

    mysql_url: str = "mysql+pymysql://app:app@localhost:3306/job_queue"
    redis_url: str = "redis://localhost:6379/0"
    redis_queue_db: int = 1

    link_create_limit_per_minute: int = 30
    redirect_limit_per_minute: int = 240

    analytics_queue_key: str = "analytics:click_events"
    dead_letter_queue_key: str = "jobs:dead_letter"


settings = Settings()
