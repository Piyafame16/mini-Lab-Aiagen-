from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )

    database_url: str
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "llama3:8b"
    storage_path: str = "../storage"
    max_image_size_mb: int = 20

    @property
    def max_image_size_bytes(self) -> int:
        return self.max_image_size_mb * 1024 * 1024

    @property
    def originals_path(self) -> Path:
        return Path(self.storage_path) / "originals"

    @property
    def annotated_path(self) -> Path:
        return Path(self.storage_path) / "annotated"


settings = Settings()
