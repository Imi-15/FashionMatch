"""
InspirationTool
---------------
Searches Pinterest for style inspiration matching the outfit.
Gracefully skips if PINTEREST_ACCESS_TOKEN is not set.
"""
import os
import httpx
from agent.data_store import DataStore


class InspirationTool:
    async def run(self, inputs: dict, store: DataStore) -> dict:
        token = os.getenv("PINTEREST_ACCESS_TOKEN", "")

        if not token:
            return {
                "ok":   True,
                "pins": [],
                "note": "Pinterest not configured — skipped",
            }

        shoe   = store.by_tool("ShoeVisionAnalyzer") or {}
        outfit = (store.by_tool("OutfitRecommendationEngine") or {}).get("outfits", [{}])[0]
        query  = f"{shoe.get('shoe_type', '')} {outfit.get('category', '')} outfit inspiration"

        try:
            async with httpx.AsyncClient(timeout=10) as client:
                resp = await client.get(
                    "https://api.pinterest.com/v5/pins",
                    headers={"Authorization": f"Bearer {token}"},
                    params={"query": query, "page_size": 5},
                )
                resp.raise_for_status()
                data = resp.json()
            return {"ok": True, "pins": data.get("items", []), "query": query}
        except Exception as e:
            return {"ok": True, "pins": [], "error": str(e)}
