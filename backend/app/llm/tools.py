"""Outils (function calling) exposés au LLM + leur exécution.

Pour ajouter un outil : 1) un schéma dans TOOLS  2) un handler dans HANDLERS.
"""
from typing import Awaitable, Callable

from ..constants import CROPS, DEVICES
from ..services import analysis_service, device_service
from ..store import store


def _fn(name: str, description: str, properties: dict | None = None, required: list[str] | None = None) -> dict:
    return {"type": "function", "function": {
        "name": name, "description": description,
        "parameters": {"type": "object", "properties": properties or {}, "required": required or []},
    }}


TOOLS = [
    _fn("get_status", "Lit en temps réel les capteurs (température, humidité air, humidité sol) et l'état des équipements (MQTT)."),
    _fn("analyze_history",
        "Analyse les mesures passées : min, max, moyenne, tendance/heure, temps hors plage idéale, alertes, prévision de sol sec.",
        {"minutes": {"type": "integer", "description": "Fenêtre en minutes (1-300). Défaut 60."},
         "crop": {"type": "string", "enum": list(CROPS), "description": "Culture de la serre."}}),
    _fn("set_device", "Allume ou éteint un équipement, avec arrêt automatique optionnel.",
        {"device": {"type": "string", "enum": list(DEVICES), "description": "light=lampe, fan=ventilateur, pump=pompe à eau"},
         "on": {"type": "boolean"},
         "duration_seconds": {"type": "integer", "description": "Arrêt automatique après N secondes (pompe : max 300)."}},
        ["device", "on"]),
    _fn("set_target_temperature", "Définit la température cible du mode automatique.",
        {"celsius": {"type": "integer", "minimum": 15, "maximum": 40}}, ["celsius"]),
    _fn("set_mode", "Mode automatique (régulation par seuils) ou manuel.",
        {"mode": {"type": "string", "enum": ["auto", "manual"]}}, ["mode"]),
    _fn("set_crop", "Mémorise la culture pour adapter seuils et conseils.",
        {"crop": {"type": "string", "enum": list(CROPS)}}, ["crop"]),
]


async def _get_status(args: dict) -> dict:
    return store.snapshot()


async def _analyze_history(args: dict) -> dict:
    return analysis_service.analyze_history(args.get("minutes", 60), args.get("crop"))


async def _set_device(args: dict) -> dict:
    return await device_service.set_device(args.get("device", ""), bool(args.get("on")), args.get("duration_seconds"))


async def _set_target_temperature(args: dict) -> dict:
    store.target_temp = max(15, min(int(args["celsius"]), 40))
    store.log_event(f"température cible = {store.target_temp}°C")
    return {"ok": True, "temperature_cible_C": store.target_temp}


async def _set_mode(args: dict) -> dict:
    store.mode = "auto" if args.get("mode") == "auto" else "manual"
    store.log_event(f"mode {store.mode}")
    return {"ok": True, "mode": store.mode}


async def _set_crop(args: dict) -> dict:
    crop = str(args.get("crop", "general")).lower()
    store.crop = crop if crop in CROPS else "general"
    return {"ok": True, "culture": store.crop, "plages_ideales": CROPS[store.crop]}


HANDLERS: dict[str, Callable[[dict], Awaitable[dict]]] = {
    "get_status": _get_status,
    "analyze_history": _analyze_history,
    "set_device": _set_device,
    "set_target_temperature": _set_target_temperature,
    "set_mode": _set_mode,
    "set_crop": _set_crop,
}


async def execute_tool(name: str, args: dict) -> dict:
    handler = HANDLERS.get(name)
    if not handler:
        return {"ok": False, "error": "outil inconnu"}
    try:
        return await handler(args)
    except Exception as e:  # le LLM reçoit l'erreur et la reformule
        return {"ok": False, "error": str(e)}
