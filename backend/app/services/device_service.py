"""Commande des équipements : validation, sécurité pompe, confirmation, arrêt programmé."""
import asyncio
from typing import Optional

from ..constants import CONFIRM_TIMEOUT_S, DEVICES, PUMP_DEFAULT_S, PUMP_MAX_S
from ..store import store
from .mqtt_service import mqtt_service


async def _wait_confirmation(device: str, on: bool) -> bool:
    """Attend que l'ESP32 confirme le nouvel état dans greenbot/state."""
    for _ in range(int(CONFIRM_TIMEOUT_S / 0.2)):
        await asyncio.sleep(0.2)
        if store.state.get(device) == on:
            return True
    return False


async def _publish_and_confirm(device: str, on: bool) -> bool:
    if not mqtt_service.publish_command(device, on):
        return False
    return await _wait_confirmation(device, on)


def cancel_timer(device: str) -> None:
    handle = store.timers.pop(device, None)
    if handle:
        handle.cancel()


async def _auto_off(device: str) -> None:
    store.timers.pop(device, None)
    ok = await _publish_and_confirm(device, False)
    store.log_event(f"{DEVICES[device]['label']} coupé(e) automatiquement (durée écoulée) ok={ok}")


async def set_device(device: str, on: bool, duration_seconds: Optional[int] = None) -> dict:
    if device not in DEVICES:
        return {"ok": False, "error": f"équipement inconnu ({', '.join(DEVICES)})"}
    if not store.online:
        return {"ok": False, "error": "ESP32 hors ligne"}

    cancel_timer(device)
    duration = None
    if on:
        if device == "pump":
            duration = max(1, min(int(duration_seconds or PUMP_DEFAULT_S), PUMP_MAX_S))
        elif duration_seconds:
            duration = max(1, int(duration_seconds))

    if not await _publish_and_confirm(device, on):
        return {"ok": False, "error": "l'ESP32 n'a pas confirmé la commande"}

    if on and duration:
        loop = asyncio.get_running_loop()
        store.timers[device] = loop.call_later(duration, lambda d=device: asyncio.ensure_future(_auto_off(d)))

    store.log_event(f"{DEVICES[device]['label']} {'ON' if on else 'OFF'}" + (f" pendant {duration}s" if on and duration else ""))
    return {"ok": True, "device": device, "on": on, "duration_seconds": duration}
