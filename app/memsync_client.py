"""MemSync REST client — https://docs.opengradient.ai/developers/memsync/"""

from __future__ import annotations

import httpx

MEMSYNC_BASE = "https://api.memchat.io/v1"


class MemSyncClient:
    def __init__(self, api_key: str) -> None:
        self._headers = {
            "X-API-Key": api_key,
            "Content-Type": "application/json",
        }

    async def store_conversation(
        self,
        messages: list[dict[str, str]],
        *,
        agent_id: str = "og-assistant",
        thread_id: str,
        source: str = "chat",
    ) -> dict:
        async with httpx.AsyncClient(timeout=60.0) as client:
            response = await client.post(
                f"{MEMSYNC_BASE}/memories",
                headers=self._headers,
                json={
                    "messages": messages,
                    "agent_id": agent_id,
                    "thread_id": thread_id,
                    "source": source,
                },
            )
            response.raise_for_status()
            return response.json()

    async def search(
        self,
        query: str,
        *,
        limit: int = 5,
        rerank: bool = True,
    ) -> dict:
        async with httpx.AsyncClient(timeout=60.0) as client:
            response = await client.post(
                f"{MEMSYNC_BASE}/memories/search",
                headers=self._headers,
                json={"query": query, "limit": limit, "rerank": rerank},
            )
            response.raise_for_status()
            return response.json()

    async def get_profile(self) -> dict:
        async with httpx.AsyncClient(timeout=60.0) as client:
            response = await client.get(
                f"{MEMSYNC_BASE}/users/profile",
                headers={"X-API-Key": self._headers["X-API-Key"]},
            )
            response.raise_for_status()
            return response.json()


class DemoMemSyncClient:
    """In-memory stand-in when no MemSync API key is set."""

    def __init__(self) -> None:
        self._threads: dict[str, list[dict[str, str]]] = {}
        self._facts: list[dict] = []

    async def store_conversation(
        self,
        messages: list[dict[str, str]],
        *,
        agent_id: str = "og-assistant",
        thread_id: str,
        source: str = "chat",
    ) -> dict:
        self._threads.setdefault(thread_id, []).extend(messages)
        for msg in messages:
            if msg.get("role") == "user":
                content = msg.get("content", "")
                if len(content) > 12:
                    self._facts.append(
                        {
                            "id": f"demo_{len(self._facts)}",
                            "memory": content[:200],
                            "categories": ["demo"],
                            "type": "semantic",
                            "source": source,
                            "thread_id": thread_id,
                        }
                    )
        return {
            "status": "demo_stored",
            "thread_id": thread_id,
            "agent_id": agent_id,
            "message_count": len(messages),
        }

    async def search(
        self,
        query: str,
        *,
        limit: int = 5,
        rerank: bool = True,
    ) -> dict:
        query_lower = query.lower()
        matches = [
            f
            for f in self._facts
            if any(word in f["memory"].lower() for word in query_lower.split() if len(word) > 3)
        ][:limit]
        if not matches and self._facts:
            matches = self._facts[-limit:]

        return {
            "user_bio": "Demo user — set MEMSYNC_API_KEY for real MemSync profiles.",
            "memories": matches,
            "demo": True,
            "rerank": rerank,
        }

    async def get_profile(self) -> dict:
        return {
            "user_bio": "Demo profile (local memory only)",
            "profiles": [],
            "insights": [f["memory"] for f in self._facts[-5:]],
            "demo": True,
        }
