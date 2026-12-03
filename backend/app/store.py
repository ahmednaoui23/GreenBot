"""État partagé en mémoire (dernière mesure, historique, mode, journal d'actions).

Pour passer à plusieurs serres / à une base de données, remplacer cette classe
(ex. par une table SQLite/InfluxDB) sans toucher aux services.
"""
import time
from collections import deque
from datetime import datetime

from .constants import HISTORY_INTERVAL_S, HISTORY_MAXLEN, STALE_AFTER_S


class Store:
    def __init__(self) -> None:
        self.state: dict = {}
        self.last_seen: float = 0.0
        self.online: bool = False
        self.history: deque = deque(maxlen=HISTORY_MAXLEN)
        self.events: deque = deque(maxlen=100)
        self.mode: str = "manual"
        self.target_temp: int = 25
        self.crop: str = "general"
        self.timers: dict = {}
        self.last_auto_pump: float = 0.0
        self._last_hist: float = 0.0

    # --- helpers
    def fresh(self) -> bool:
        return self.online and (time.time() - self.last_seen) < STALE_AFTER_S

    def log_event(self, text: str) -> None:
        self.events.append({"t": datetime.now().strftime("%H:%M:%S"), "event": text})

    # --- écriture (appelé par le service MQTT)
    def update_from_mqtt(self, data: dict) -> None:
        now = time.time()
        self.state = data
        self.last_seen = now
        self.online = True
        numeric = all(isinstance(data.get(k), (int, float)) for k in ("temp", "hum", "soil"))
        if numeric and now - self._last_hist >= HISTORY_INTERVAL_S:
            self._last_hist = now
            self.history.append({"ts": now, "temp": data["temp"], "hum": data["hum"], "soil": data["soil"]})

    # --- lecture
    def snapshot(self) -> dict:
        """Vue détaillée donnée au LLM."""
        s = self.state
        return {
            "esp32_en_ligne": self.fresh(),
            "capteurs": {
                "temperature_C": s.get("temp"),
                "humidite_air_pct": s.get("hum"),
                "humidite_sol_pct": s.get("soil"),
            },
            "equipements": {"lampe": s.get("light"), "ventilateur": s.get("fan"), "pompe": s.get("pump")},
            "mode": self.mode,
            "temperature_cible_C": self.target_temp,
            "culture": self.crop,
            "pompe_arret_auto_programme": "pump" in self.timers,
        }

    def public_state(self) -> dict:
        """Vue simple consommée par le frontend."""
        s = self.state
        return {
            "online": self.fresh(),
            "temp": s.get("temp"), "hum": s.get("hum"), "soil": s.get("soil"),
            "light": s.get("light", False), "fan": s.get("fan", False),
            "fanSpeed": s.get("fanSpeed", 100), "pump": s.get("pump", False),
            "mode": self.mode, "targetTemp": self.target_temp, "crop": self.crop,
        }


store = Store()
