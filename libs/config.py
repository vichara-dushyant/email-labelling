from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    mongodb_url: str = "mongodb://localhost:27017"
    mongodb_db_name: str = "email_labelling"
    openai_api_key: str
    openai_model: str = "gpt-4o-mini"
    gmail_client_id: str
    gmail_client_secret: str
    gmail_redirect_uri: str = "http://localhost:8000/api/auth/gmail/callback"
    redirect_url: str = "http://localhost:3000"  # frontend app URL

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")


@lru_cache
def get_configs() -> Settings:
    return Settings()
