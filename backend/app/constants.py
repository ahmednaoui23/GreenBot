"""Constantes métier : topics MQTT, équipements, limites de sécurité, cultures.

Pour ajouter un équipement : l'ajouter dans DEVICES (+ ESP32 + frontend/js/state.js).
Pour ajouter une culture : l'ajouter dans CROPS.
"""

# --- Topics MQTT (identiques au firmware ESP32)
T_STATE = "greenbot/state"      # ESP32 -> {"temp","hum","soil","light","fan","fanSpeed","pump"} (retenu)
T_STATUS = "greenbot/status"    # "online" | "offline" (dernière volonté)

DEVICES: dict[str, dict] = {
    "light": {"label": "lampe",       "topic": "greenbot/cmd/light"},
    "fan":   {"label": "ventilateur", "topic": "greenbot/cmd/fan"},
    "pump":  {"label": "pompe à eau", "topic": "greenbot/cmd/pump"},
}

# --- Sécurité / timings
PUMP_MAX_S = 300              # même limite que l'ESP32
PUMP_DEFAULT_S = 60
STALE_AFTER_S = 15            # données ESP32 périmées après N secondes
CONFIRM_TIMEOUT_S = 4         # attente de confirmation d'une commande
HISTORY_INTERVAL_S = 5        # 1 point d'historique / 5 s
HISTORY_MAXLEN = 4000         # ~5 h
AUTO_PUMP_COOLDOWN_S = 600
AUTO_PUMP_DURATION_S = 60
AUTO_LOOP_PERIOD_S = 5

# --- Plages idéales par culture : (min, max)
CROPS: dict[str, dict[str, tuple[int, int]]] = {
    "general":   {"temp": (15, 30), "hum": (40, 75), "soil": (35, 65)},
    "tomate":    {"temp": (18, 27), "hum": (55, 75), "soil": (50, 70)},
    "poivron":   {"temp": (20, 28), "hum": (50, 70), "soil": (50, 70)},
    "concombre": {"temp": (20, 30), "hum": (60, 80), "soil": (55, 75)},
    "laitue":    {"temp": (12, 22), "hum": (50, 70), "soil": (50, 70)},
    "fraise":    {"temp": (15, 25), "hum": (55, 75), "soil": (50, 65)},
    "menthe":    {"temp": (15, 27), "hum": (50, 70), "soil": (55, 75)},
}
