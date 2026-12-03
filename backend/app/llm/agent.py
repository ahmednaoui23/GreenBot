"""Boucle agent : message -> Groq -> tool_calls -> exécution -> réponse finale."""
import json
import re
from typing import Optional

import groq
from groq import AsyncGroq

from ..config import settings
from .prompts import build_system_prompt
from .tools import TOOLS, execute_tool

MAX_STEPS = 6
MAX_HISTORY = 30
PREFERRED_MODELS = [
    "llama-3.3-70b-versatile", "openai/gpt-oss-120b", "openai/gpt-oss-20b",
    "qwen/qwen3-32b", "llama-3.1-8b-instant",
]


class LLMError(Exception):
    """Erreur LLM avec un message directement affichable à l'utilisateur."""


class GreenBotAgent:
    def __init__(self) -> None:
        self._client: Optional[AsyncGroq] = None
        self._model: Optional[str] = None      # modèle de secours découvert automatiquement
        self._sessions: dict[str, list] = {}

    @property
    def available(self) -> bool:
        return bool(settings.groq_api_key)

    def _groq(self) -> AsyncGroq:
        if self._client is None:
            self._client = AsyncGroq(api_key=settings.groq_api_key)
        return self._client

    def reset(self, session_id: str) -> None:
        self._sessions.pop(session_id, None)

    def _trim(self, hist: list) -> None:
        while len(hist) > MAX_HISTORY:
            hist.pop(0)
        while hist and hist[0]["role"] != "user":
            hist.pop(0)

    async def _discover_model(self) -> str:
        """Interroge Groq pour choisir un modèle réellement disponible pour cette clé."""
        ids = [m.id for m in (await self._groq().models.list()).data]
        for name in PREFERRED_MODELS:
            if name in ids:
                return name
        for name in ids:
            if not re.search(r"whisper|guard|tts|orpheus|compound|safeguard|prompt", name, re.I):
                return name
        raise LLMError("Aucun modèle Groq utilisable avec cette clé.")

    async def _complete(self, hist: list):
        for attempt in range(3):
            try:
                return await self._groq().chat.completions.create(
                    model=self._model or settings.groq_model,
                    messages=[{"role": "system", "content": build_system_prompt()}, *hist],
                    tools=TOOLS, tool_choice="auto",
                    temperature=settings.llm_temperature, max_tokens=settings.llm_max_tokens,
                )
            except groq.AuthenticationError:
                raise LLMError("Clé Groq invalide ou révoquée (401). Crée une nouvelle clé sur console.groq.com "
                               "et mets-la dans backend/.env (GROQ_API_KEY), puis relance le serveur.")
            except groq.RateLimitError:
                raise LLMError("Quota Groq atteint (429). Réessaie dans quelques instants.")
            except groq.APIConnectionError:
                raise LLMError("Impossible de joindre api.groq.com (réseau, proxy ou pare-feu).")
            except (groq.NotFoundError, groq.BadRequestError) as e:
                text = str(e).lower()
                if "model" in text and any(k in text for k in ("decommission", "not found", "does not exist", "access")):
                    self._model = await self._discover_model()     # modèle retiré -> on en choisit un autre
                    continue
                if "tool" in text and attempt < 2:                  # Llama rate parfois un tool call -> retry
                    continue
                raise LLMError(f"Requête refusée par Groq : {e}")
        raise LLMError("Échec de l'appel Groq après plusieurs essais.")

    async def run(self, session_id: str, text: str) -> tuple[str, list]:
        hist = self._sessions.setdefault(session_id, [])
        self._trim(hist)
        rollback = len(hist)
        hist.append({"role": "user", "content": text})
        actions: list = []
        try:
            for _ in range(MAX_STEPS):
                msg = (await self._complete(hist)).choices[0].message
                if not msg.tool_calls:
                    reply = msg.content or "👍"
                    hist.append({"role": "assistant", "content": reply})
                    return reply, actions

                hist.append({
                    "role": "assistant", "content": msg.content or "",
                    "tool_calls": [{"id": tc.id, "type": "function",
                                    "function": {"name": tc.function.name, "arguments": tc.function.arguments or "{}"}}
                                   for tc in msg.tool_calls],
                })
                for tc in msg.tool_calls:
                    try:
                        args = json.loads(tc.function.arguments or "{}")
                    except json.JSONDecodeError:
                        args = {}
                    result = await execute_tool(tc.function.name, args)
                    actions.append({"tool": tc.function.name, "args": args, "result": result})
                    hist.append({"role": "tool", "tool_call_id": tc.id,
                                 "content": json.dumps(result, ensure_ascii=False)})
            return "⚠️ Trop d'étapes, reformule plus simplement.", actions
        except Exception:
            del hist[rollback:]
            raise


agent = GreenBotAgent()