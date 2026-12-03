"""Modèles Pydantic (entrées des routes)."""
from typing import Optional

from pydantic import BaseModel, Field


class ChatIn(BaseModel):
    message: str = Field(min_length=1, max_length=1000)
    session_id: str = "default"


class CmdIn(BaseModel):
    device: str
    on: bool
    duration_seconds: Optional[int] = Field(default=None, ge=1, le=3600)


class ConfigIn(BaseModel):
    mode: Optional[str] = None
    target_temp: Optional[int] = None
    crop: Optional[str] = None


class AnalysisIn(BaseModel):
    minutes: int = Field(default=60, ge=1, le=300)
    crop: Optional[str] = None
    summary: str = Field(default="", max_length=2000)