"""Archivage des analyses dans SQLite : enregistrer, lister, lire, supprimer."""
import json
from datetime import datetime, timezone
from typing import Optional

from ..constants import CROPS
from ..db import get_conn

SUMMARY_MAX = 2000


def _row_to_dict(row, full: bool) -> dict:
    d = {
        "id": row["id"], "created_at": row["created_at"], "crop": row["crop"],
        "minutes": row["minutes"], "nb_points": row["nb_points"],
        "summary": row["summary"], "alerts": json.loads(row["alerts"]),
    }
    stats = json.loads(row["stats"])
    if full:
        d["stats"] = stats
    else:  # vue compacte : valeurs clés seulement (utile pour comparer sans tout charger)
        d["resume_stats"] = {
            k: {"moyenne": v.get("moyenne"), "tendance_par_heure": v.get("tendance_par_heure"),
                "pct_temps_hors_plage": v.get("pct_temps_hors_plage")}
            for k, v in stats.items()
        }
    return d


def save_analysis(analysis: dict, summary: str = "") -> dict:
    """Enregistre le résultat de analysis_service.analyze_history. Refuse une analyse invalide."""
    if not isinstance(analysis, dict) or not analysis.get("ok"):
        return {"ok": False, "error": "analyse invalide ou incomplète, rien n'est enregistré"}
    for key in ("culture", "fenetre_minutes", "nb_points", "stats", "alertes"):
        if key not in analysis:
            return {"ok": False, "error": f"analyse incomplète (champ manquant : {key})"}

    created_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
    with get_conn() as conn:
        cur = conn.execute(
            "INSERT INTO analyses (created_at, crop, minutes, nb_points, summary, alerts, stats) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            (created_at, analysis["culture"], int(analysis["fenetre_minutes"]), int(analysis["nb_points"]),
             (summary or "").strip()[:SUMMARY_MAX],
             json.dumps(analysis["alertes"], ensure_ascii=False),
             json.dumps(analysis["stats"], ensure_ascii=False)),
        )
        new_id = cur.lastrowid
    return {"ok": True, "id": new_id, "created_at": created_at}


def list_analyses(limit: int = 20, crop: Optional[str] = None, full: bool = False) -> list[dict]:
    limit = max(1, min(int(limit), 100))
    sql, params = "SELECT * FROM analyses", []
    if crop:
        sql += " WHERE crop = ?"
        params.append(crop.lower())
    sql += " ORDER BY id DESC LIMIT ?"
    params.append(limit)
    with get_conn() as conn:
        rows = conn.execute(sql, params).fetchall()
    return [_row_to_dict(r, full) for r in rows]


def get_analysis(analysis_id: int) -> Optional[dict]:
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM analyses WHERE id = ?", (analysis_id,)).fetchone()
    return _row_to_dict(row, True) if row else None


def delete_analysis(analysis_id: int) -> bool:
    with get_conn() as conn:
        return conn.execute("DELETE FROM analyses WHERE id = ?", (analysis_id,)).rowcount > 0


def valid_crop(crop: Optional[str]) -> bool:
    return crop is None or crop.lower() in CROPS