"""Define environment-based settings for the preview API."""

from pydantic_settings import BaseSettings, SettingsConfigDict


class ApiSettings(BaseSettings):
    """Configure API documentation visibility."""

    model_config = SettingsConfigDict(env_prefix="FANMATE_API_")

    docs_enabled: bool = False
