from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    redis_url: str = Field(default="redis://localhost:6379/0")

    # PostgreSQL, only used on Kubernetes (homework 3).
    # The Helm chart fills these in. If db_write_host is empty, the app uses Redis.
    db_write_host: str = ""  # the primary: takes the writes
    db_read_host: str = ""  # the replica: answers the reads
    db_name: str = "app"
    db_user: str = "app"
    db_password: str = ""
