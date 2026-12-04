from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    fhir_base_url: str = "http://localhost:8090/fhir"
    fhir_timeout_seconds: float = 30.0


@lru_cache
def get_settings() -> Settings:
    return Settings()
