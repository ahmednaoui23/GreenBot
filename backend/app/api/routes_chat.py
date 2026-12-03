"""Routes du chatbot (LLM)."""
import logging

from fastapi import APIRouter, HTTPException

from ..llm.agent import agent
from ..store import store
from .schemas import ChatIn

log = logging.getLogger("greenbot.chat")
router = APIRouter(prefix="/api", tags=["chat"])


@router.post("/chat")
async def chat(body: ChatIn):
    if not agent.available:
        raise HTTPException(503, "GROQ_API_KEY non configurée côté serveur")
    try:
        reply, actions = await agent.run(body.session_id, body.message.strip())
    except Exception as e:
        log.exception("erreur LLM")
        raise HTTPException(502, f"Erreur LLM : {e}")
    return {"reply": reply, "actions": actions, "state": store.public_state()}


@router.delete("/chat/{session_id}")
def reset_session(session_id: str):
    agent.reset(session_id)
    return {"ok": True}
