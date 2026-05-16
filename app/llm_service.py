"""OpenGradient TEE LLM — https://docs.opengradient.ai/developers/sdk/llm"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

SETTLEMENT_MODES = {
    "PRIVATE": "PRIVATE",
    "INDIVIDUAL_FULL": "INDIVIDUAL_FULL",
    "BATCH_HASHED": "BATCH_HASHED",
}

TEE_MODELS = [
    {"id": "GPT_5", "label": "OpenAI GPT-5", "enum": "GPT_5"},
    {"id": "GPT_4_1_2025_04_14", "label": "OpenAI GPT-4.1", "enum": "GPT_4_1_2025_04_14"},
    {"id": "CLAUDE_SONNET_4_6", "label": "Claude Sonnet 4.6", "enum": "CLAUDE_SONNET_4_6"},
    {"id": "GEMINI_2_5_FLASH", "label": "Gemini 2.5 Flash", "enum": "GEMINI_2_5_FLASH"},
]


@dataclass
class ChatResult:
    content: str
    payment_hash: str | None
    settlement_tx: str | None
    model: str
    settlement_mode: str
    demo: bool = False


class OpenGradientLLMService:
    def __init__(self, private_key: str) -> None:
        self._private_key = private_key
        self._llm: Any = None
        self._og: Any = None

    def _ensure_client(self) -> None:
        if self._llm is not None:
            return
        import opengradient as og

        self._og = og
        self._llm = og.LLM(private_key=self._private_key)

    def _resolve_model(self, model_id: str) -> Any:
        import opengradient as og

        enum_name = model_id
        for entry in TEE_MODELS:
            if entry["id"] == model_id:
                enum_name = entry["enum"]
                break
        return getattr(og.TEE_LLM, enum_name, og.TEE_LLM.GPT_4_1_2025_04_14)

    def _resolve_settlement(self, mode: str) -> Any:
        import opengradient as og

        mapping = {
            "PRIVATE": og.x402SettlementMode.PRIVATE,
            "INDIVIDUAL_FULL": og.x402SettlementMode.INDIVIDUAL_FULL,
            "BATCH_HASHED": og.x402SettlementMode.BATCH_HASHED,
        }
        return mapping.get(mode, og.x402SettlementMode.BATCH_HASHED)

    async def chat(
        self,
        messages: list[dict[str, str]],
        *,
        model_id: str = "GPT_4_1_2025_04_14",
        max_tokens: int = 512,
        temperature: float = 0.3,
        settlement_mode: str = "BATCH_HASHED",
    ) -> ChatResult:
        self._ensure_client()
        model = self._resolve_model(model_id)
        settlement = self._resolve_settlement(settlement_mode)

        result = await self._llm.chat(
            model=model,
            messages=messages,
            max_tokens=max_tokens,
            temperature=temperature,
            x402_settlement_mode=settlement,
        )

        content = ""
        if result.chat_output:
            content = result.chat_output.get("content", "") or str(result.chat_output)

        return ChatResult(
            content=content,
            payment_hash=getattr(result, "payment_hash", None),
            settlement_tx=getattr(result, "data_settlement_transaction_hash", None),
            model=model_id,
            settlement_mode=settlement_mode,
        )


class DemoLLMService:
    """Simulates TEE-verified responses when OG_PRIVATE_KEY is not set."""

    async def chat(
        self,
        messages: list[dict[str, str]],
        *,
        model_id: str = "GPT_4_1_2025_04_14",
        max_tokens: int = 512,
        temperature: float = 0.3,
        settlement_mode: str = "BATCH_HASHED",
    ) -> ChatResult:
        last_user = next(
            (m["content"] for m in reversed(messages) if m.get("role") == "user"),
            "",
        )
        memory_hint = ""
        for m in messages:
            if m.get("role") == "system" and "Relevant memories" in m.get("content", ""):
                memory_hint = "\n\n(Saya memakai konteks MemSync dari percakapan sebelumnya.)"
                break

        reply = (
            f"[Mode Demo — tanpa $OPG di Base]\n\n"
            f"Model simulasi: {model_id} | Settlement: {settlement_mode}\n\n"
            f"Anda bertanya: \"{last_user[:300]}\"\n\n"
            f"Inferensi TEE sungguhan membutuhkan `OG_PRIVATE_KEY` dan token $OPG "
            f"pada Base (lihat docs.opengradient.ai).{memory_hint}\n\n"
            f"Setelah dikonfigurasi, respons akan datang dari jaringan OpenGradient "
            f"dengan bukti x402 dan hash pembayaran."
        )
        return ChatResult(
            content=reply,
            payment_hash="0xdemo0000000000000000000000000000000000000000000000000000000000",
            settlement_tx=None,
            model=model_id,
            settlement_mode=settlement_mode,
            demo=True,
        )
