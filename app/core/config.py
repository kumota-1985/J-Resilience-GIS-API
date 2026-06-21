from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    PROJECT_NAME: str = "J-Resilience GIS API"
    VERSION: str = "1.0.0"
    API_PREFIX: str = "/api"

    # SettingsConfigDict defines configuration for Pydantic v2 Settings class
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True
    )

settings = Settings()
