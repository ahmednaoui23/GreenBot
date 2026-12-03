"""Configuration centralisée (variables d'environnement / fichier .env)."""
import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()


def _csv(name: str, default: str = "*") -> list[str]:
    return [v.strip() for v in os.getenv(name, default).split(",") if v.strip()]


@dataclass(frozen=True)
class Settings:
    # MQTT
    mqtt_host: str = os.getenv("MQTT_HOST", "localhost")
    mqtt_port: int = int(os.getenv("MQTT_PORT", "1883"))
    mqtt_user: str = os.getenv("MQTT_USER", "")
    mqtt_pass: str = os.getenv("MQTT_PASS", "")
    # LLM
    groq_api_key: str = os.getenv("GROQ_API_KEY", "")
    groq_model: str = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")
    llm_temperature: float = float(os.getenv("LLM_TEMPERATURE", "0.3"))
    llm_max_tokens: int = int(os.getenv("LLM_MAX_TOKENS", "1000"))
    # Base de données
    db_path: str = os.getenv("DB_PATH", str(Path(__file__).resolve().parents[1] / "data" / "greenbot.db"))
    # HTTP
    cors_origins: list[str] = field(default_factory=lambda: _csv("CORS_ORIGINS"))
    frontend_dir: Path = Path(
        os.getenv("FRONTEND_DIR", str(Path(__file__).resolve().parents[2] / "frontend"))
    )


settings = Settings()