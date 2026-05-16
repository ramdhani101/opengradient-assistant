"""OpenGradient Memory Assistant — medium-tier demo app."""

from __future__ import annotations

import uuid
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from app.config import settings
from app.llm_service import (
    SETTLEMENT_MODES,
    TEE_MODELS,
    DemoLLMService,
    OpenGradientLLMService,
)
from app.memsync_client import DemoMemSyncClient, MemSyncClient

STATIC_DIR = Path(__file__).resolve().parent.parent / "static"

app = FastAPI(
    title="OpenGradient Memory Assistant",
    description=(
        "Chat dengan LLM terverifikasi (TEE + x402) dan memori jangka panjang MemSync. "
        "Berdasarkan dokumentasi https://docs.opengradient.ai/"
    ),
    version="1.0.0",
)

_memsync: MemSyncClient | DemoMemSyncClient | None = None
_llm: OpenGradientLLMService | DemoLLMService | None = None


def get_memsync() -> MemSyncClient | DemoMemSyncClient:
    global _memsync
    if _memsync is None:
        if settings.memsync_configured:
            _memsync = MemSyncClient(settings.memsync_api_key)  # type: ignore[arg-type]
        else:
            _memsync = DemoMemSyncClient()
    return _memsync


def get_llm() -> OpenGradientLLMService | DemoLLMService:
    global _llm
    if _llm is None:
        if settings.llm_configured:
            _llm = OpenGradientLLMService(settings.og_private_key)  # type: ignore[arg-type]
        else:
            _llm = DemoLLMService()
    return _llm


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=8000)
    thread_id: str | None = None
    model: str = "GPT_4_1_2025_04_14"
    settlement_mode: str = "BATCH_HASHED"
    use_memory: bool = True
    max_tokens: int = Field(default=512, ge=32, le=4096)
    temperature: float = Field(default=0.3, ge=0.0, le=1.5)


class ChatResponse(BaseModel):
    reply: str
    thread_id: str
    payment_hash: str | None = None
    settlement_tx: str | None = None
    explorer_url: str | None = None
    memories_used: list[dict] = []
    user_bio: str | None = None
    demo: bool = False
    model: str
    settlement_mode: str


@app.on_event("startup")
async def startup() -> None:
    get_memsync()
    get_llm()


@app.get("/api/health")
async def health() -> dict:
    return {
        "status": "ok",
        "llm_configured": settings.llm_configured,
        "memsync_configured": settings.memsync_configured,
        "demo_mode": settings.effective_demo_mode,
        "docs": "https://docs.opengradient.ai/",
    }


@app.get("/api/config")
async def config() -> dict:
    return {
        "models": TEE_MODELS,
        "settlement_modes": list(SETTLEMENT_MODES.keys()),
        "llm_configured": settings.llm_configured,
        "memsync_configured": settings.memsync_configured,
        "demo_mode": settings.effective_demo_mode,
        "payment": {
            "network": "Base",
            "token": "$OPG",
            "contract": "0xFbC2051AE2265686a469421b2C5A2D5462FbF5eB",
        },
    }


@app.get("/api/profile")
async def profile() -> dict:
    try:
        return await get_memsync().get_profile()
    except Exception as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


@app.post("/api/chat", response_model=ChatResponse)
async def chat(body: ChatRequest) -> ChatResponse:
    thread_id = body.thread_id or str(uuid.uuid4())
    memsync = get_memsync()
    llm = get_llm()

    memories_used: list[dict] = []
    user_bio: str | None = None

    if body.use_memory:
        try:
            search_result = await memsync.search(
                body.message,
                limit=5,
                rerank=True,
            )
            memories_used = search_result.get("memories", [])
            user_bio = search_result.get("user_bio")
        except Exception:
            pass

    system_parts = [
        "You are a helpful assistant powered by OpenGradient verified AI infrastructure.",
        "Respond in the same language the user uses.",
    ]
    if user_bio:
        system_parts.append(f"User bio: {user_bio}")
    if memories_used:
        memory_text = "\n".join(
            f"- {m.get('memory', m)}" for m in memories_used[:5]
        )
        system_parts.append(f"Relevant memories from MemSync:\n{memory_text}")

    messages: list[dict[str, str]] = [
        {"role": "system", "content": "\n\n".join(system_parts)},
        {"role": "user", "content": body.message},
    ]

    if body.settlement_mode not in SETTLEMENT_MODES:
        raise HTTPException(status_code=400, detail="Invalid settlement_mode")

    try:
        result = await llm.chat(
            messages,
            model_id=body.model,
            max_tokens=body.max_tokens,
            temperature=body.temperature,
            settlement_mode=body.settlement_mode,
        )
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"LLM error: {exc}") from exc

    store_messages = [
        {"role": "user", "content": body.message},
        {"role": "assistant", "content": result.content},
    ]
    try:
        await memsync.store_conversation(
            store_messages,
            thread_id=thread_id,
        )
    except Exception:
        pass

    explorer_url = None
    if result.settlement_tx:
        explorer_url = (
            f"https://explorer.opengradient.ai/tx/{result.settlement_tx}?tab=index"
        )

    return ChatResponse(
        reply=result.content,
        thread_id=thread_id,
        payment_hash=result.payment_hash,
        settlement_tx=result.settlement_tx,
        explorer_url=explorer_url,
        memories_used=memories_used,
        user_bio=user_bio,
        demo=result.demo,
        model=result.model,
        settlement_mode=result.settlement_mode,
    )


@app.get("/")
async def index() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")


app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
