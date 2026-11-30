"""Configuration settings for The Café Companion backend."""

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    """Application runtime configuration."""

    # No default: when unset, the Google client libraries use the gcloud default project.
    project_id: str | None = os.getenv("GCP_PROJECT_ID")
    location: str = os.getenv("GCP_LOCATION", "global")
    gemini_model: str = os.getenv("GEMINI_MODEL", "gemini-3.5-flash")
    use_memory_store: bool = os.getenv("USE_MEMORY_STORE", "0") == "1"
    cafe_name: str = os.getenv("CAFE_NAME", "Solstice Roastery & Café")


settings = Settings()
