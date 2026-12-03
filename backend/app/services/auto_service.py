"""Mode automatique : régulation par seuils (tourne en tâche de fond)."""
import asyncio
import logging
import time

from ..constants import AUTO_LOOP_PERIOD_S, AUTO_PUMP_COOLDOWN_S, AUTO_PUMP_DURATION_S
from ..store import store
from .device_service import set_device

log = logging.getLogger("greenbot.auto")


async def _regulate() -> None:
    s, target = store.state, store.target_temp
    temp, hum, soil = s.get("temp"), s.get("hum"), s.get("soil")

    if temp is not None and hum is not None:
        if (temp > target + 2 or hum > 80) and not s.get("fan"):
            await set_device("fan", True)
        elif temp < target and hum < 70 and s.get("fan"):
            await set_device("fan", False)

    if soil is not None:
        cooled = time.time() - store.last_auto_pump > AUTO_PUMP_COOLDOWN_S
        if soil < 35 and not s.get("pump") and cooled:
            store.last_auto_pump = time.time()
            await set_device("pump", True, AUTO_PUMP_DURATION_S)
        elif soil > 60 and s.get("pump"):
            await set_device("pump", False)


async def run_auto_loop() -> None:
    while True:
        await asyncio.sleep(AUTO_LOOP_PERIOD_S)
        if store.mode != "auto" or not store.fresh():
            continue
        try:
            await _regulate()
        except Exception:  # ne jamais tuer la boucle
            log.exception("erreur régulation auto")
