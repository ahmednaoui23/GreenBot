"""Route de diagnostic."""
from fastapi import APIRouter

from ..config import settings
from ..llm.agent import agent
from ..services.mqtt_service import mqtt_service
from ..store import store

router = APIRouter(prefix="/api", tags=["système"])


@router.get("/health")
def health():
    return {
        "api": "ok",
        "mqtt_connected": mqtt_service.connected,
        "esp32_online": store.fresh(),
        "llm_ready": agent.available,
        "model": settings.groq_model,
    }
