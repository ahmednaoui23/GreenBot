"""Point d'entrée : assemble la config, MQTT, tâches de fond, routes et frontend.

Lancer :  uvicorn app.main:app --host 0.0.0.0 --port 8000
"""
import asyncio
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from .api import routes_analyses, routes_chat, routes_devices, routes_system
from .config import settings
from .db import init_db
from .llm.agent import agent
from .services.auto_service import run_auto_loop
from .services.mqtt_service import mqtt_service

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("greenbot")


@asynccontextmanager
async def lifespan(app: FastAPI):
    if not agent.available:
        log.warning("GROQ_API_KEY manquante : /api/chat indisponible")
    init_db()
    mqtt_service.start()
    auto_task = asyncio.create_task(run_auto_loop())
    yield
    auto_task.cancel()
    mqtt_service.stop()


def create_app() -> FastAPI:
    app = FastAPI(title="GreenBot API", version="2.0", lifespan=lifespan)
    app.add_middleware(CORSMiddleware, allow_origins=settings.cors_origins,
                       allow_methods=["*"], allow_headers=["*"])
    for router in (routes_system.router, routes_devices.router, routes_chat.router, routes_analyses.router):
        app.include_router(router)
    # Le frontend est servi par FastAPI (même origine -> pas de souci CORS). Monté en dernier.
    if settings.frontend_dir.is_dir():
        app.mount("/", StaticFiles(directory=settings.frontend_dir, html=True), name="frontend")
    return app


app = create_app()