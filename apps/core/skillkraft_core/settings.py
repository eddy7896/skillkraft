"""Configuration, checked at start-up (CODE-5)."""

import os
from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field


class Settings(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    database_url: str = Field(min_length=1)
    content_dir: Path = Path("content")
    cookie_secure: bool = True
    run_cap: int = Field(default=2, ge=1, le=16)
    run_timeout_seconds: int = Field(default=20, ge=1, le=120)
    sandbox_image: str = "skillkraft-sandbox-python"


def from_environment() -> Settings:
    names = {name: name.upper() for name in Settings.model_fields}
    return Settings.model_validate({k: os.environ[v] for k, v in names.items() if v in os.environ})
