"""Analyse des données : statistiques, tendances, alertes selon la culture."""
import time
from typing import Optional

from ..constants import CROPS
from ..store import store

_LABELS = {"temp": "température_C", "hum": "humidité_air_pct", "soil": "humidité_sol_pct"}


def _trend_per_hour(points: list[tuple[float, float]]) -> Optional[float]:
    """Pente (régression linéaire) en unité/heure."""
    n = len(points)
    if n < 3:
        return None
    t0 = points[0][0]
    xs = [(t - t0) / 3600 for t, _ in points]
    ys = [v for _, v in points]
    mx, my = sum(xs) / n, sum(ys) / n
    den = sum((x - mx) ** 2 for x in xs)
    if not den:
        return None
    return round(sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / den, 2)


def analyze_history(minutes: int = 60, crop: Optional[str] = None) -> dict:
    minutes = max(1, min(int(minutes), 300))
    crop = (crop or store.crop or "general").lower()
    if crop not in CROPS:
        crop = "general"

    since = time.time() - minutes * 60
    pts = [p for p in store.history if p["ts"] >= since]
    if len(pts) < 3:
        return {"ok": False, "error": f"pas assez de données sur {minutes} min ({len(pts)} points)"}

    stats, alerts = {}, []
    for key, label in _LABELS.items():
        series = [(p["ts"], p[key]) for p in pts]
        vals = [v for _, v in series]
        lo, hi = CROPS[crop][key]
        outside = sum(1 for v in vals if v < lo or v > hi)
        stats[label] = {
            "actuel": round(vals[-1], 1),
            "min": round(min(vals), 1),
            "max": round(max(vals), 1),
            "moyenne": round(sum(vals) / len(vals), 1),
            "tendance_par_heure": _trend_per_hour(series),
            "plage_ideale": [lo, hi],
            "pct_temps_hors_plage": round(100 * outside / len(vals)),
        }
        if vals[-1] < lo:
            alerts.append(f"{label} trop basse ({vals[-1]:.1f} < {lo})")
        elif vals[-1] > hi:
            alerts.append(f"{label} trop haute ({vals[-1]:.1f} > {hi})")

    soil = stats["humidité_sol_pct"]
    slope = soil["tendance_par_heure"]
    if slope is not None and slope < 0:
        hours = (soil["actuel"] - CROPS[crop]["soil"][0]) / abs(slope)
        if hours > 0:
            soil["heures_avant_seuil_sec"] = round(hours, 1)

    return {
        "ok": True, "culture": crop, "fenetre_minutes": minutes, "nb_points": len(pts),
        "stats": stats, "alertes": alerts, "dernieres_actions": list(store.events)[-8:],
    }
