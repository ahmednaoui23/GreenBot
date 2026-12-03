"""Routes d'historique des analyses (SQLite)."""
from typing import Optional

from fastapi import APIRouter, HTTPException

from ..services import analysis_service, storage_service
from .schemas import AnalysisIn

router = APIRouter(prefix="/api", tags=["analyses"])


@router.get("/analyses")
def list_analyses(limit: int = 20, crop: Optional[str] = None):
    return {"items": storage_service.list_analyses(limit, crop)}


@router.get("/analyses/{analysis_id}")
def get_analysis(analysis_id: int):
    item = storage_service.get_analysis(analysis_id)
    if not item:
        raise HTTPException(404, "analyse introuvable")
    return item


@router.post("/analyses", status_code=201)
def create_analysis(body: AnalysisIn):
    if not storage_service.valid_crop(body.crop):
        raise HTTPException(422, "culture inconnue")
    analysis = analysis_service.analyze_history(body.minutes, body.crop)
    saved = storage_service.save_analysis(analysis, body.summary)
    if not saved.get("ok"):
        raise HTTPException(409, analysis.get("error") or saved.get("error", "échec"))
    return {**saved, "analysis": analysis}


@router.delete("/analyses/{analysis_id}")
def delete_analysis(analysis_id: int):
    if not storage_service.delete_analysis(analysis_id):
        raise HTTPException(404, "analyse introuvable")
    return {"ok": True}