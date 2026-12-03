"""Routes état / commandes directes / configuration / analyse."""
from typing import Optional

from fastapi import APIRouter, HTTPException

from ..constants import CROPS
from ..services import analysis_service, device_service
from ..store import store
from .schemas import CmdIn, ConfigIn

router = APIRouter(prefix="/api", tags=["serre"])


@router.get("/state")
def get_state():
    return store.public_state()


@router.get("/analysis")
def get_analysis(minutes: int = 60, crop: Optional[str] = None):
    return analysis_service.analyze_history(minutes, crop)


@router.post("/cmd")
async def post_cmd(c: CmdIn):
    result = await device_service.set_device(c.device, c.on, c.duration_seconds)
    if not result.get("ok"):
        raise HTTPException(502, result.get("error", "échec"))
    return {**result, "state": store.public_state()}


@router.post("/config")
def post_config(c: ConfigIn):
    if c.mode in ("auto", "manual"):
        store.mode = c.mode
    if c.target_temp is not None:
        store.target_temp = max(15, min(c.target_temp, 40))
    if c.crop in CROPS:
        store.crop = c.crop
    return store.public_state()
