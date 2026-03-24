"""
ImageGeneratorTool
------------------
Generates one image per outfit and writes the image_url back into
each outfit dict in the DataStore so the Executor returns them.

Priority:
  1. OPENAI_API_KEY set  → DALL-E 3 (returns a hosted URL)
  2. STABILITY_API_KEY   → Stability AI core (returns base64 data URI)
  3. Neither             → placehold.co URL (always works, never crashes)

Why we write back to DataStore:
  The Executor's final merge reads outfits from "OutfitRecommendationEngine".
  We mutate those same dict objects in-place so the image_urls are present
  when the API response is serialised.

Required env vars (optional — fallback works without them):
  OPENAI_API_KEY      — get from platform.openai.com
  STABILITY_API_KEY   — get from platform.stability.ai
"""

import os
import base64
import asyncio
from agent.data_store import DataStore

# ── Fallback placeholder URLs (used when no API key or on any error) ──────────
PLACEHOLDERS = {
    "office":  "https://placehold.co/400x600/1A1510/FAF7F2?text=Office+Outfit",
    "date":    "https://placehold.co/400x600/2C1810/FAF7F2?text=Date+Night",
    "gala":    "https://placehold.co/400x600/0F0F1A/FAF7F2?text=Gala+Outfit",
    "weekend": "https://placehold.co/400x600/1A2C1A/FAF7F2?text=Weekend+Look",
    "gym":     "https://placehold.co/400x600/1A1A2C/FAF7F2?text=Gym+Outfit",
    "travel":  "https://placehold.co/400x600/2C2C1A/FAF7F2?text=Travel+Look",
}


def _build_prompt(items: list, category: str, occasion: str, palette: str) -> str:
    """Build a concise fashion photography prompt from outfit items."""
    item_names = [i["name"] for i in items if i.get("name")]
    items_desc = ", ".join(item_names) if item_names else "stylish outfit"
    return (
        f"A stylish {category} outfit featuring {items_desc}. "
        f"Full body fashion model, {palette} color palette, "
        f"clean white studio background, professional fashion photography, "
        f"highly detailed, realistic, perfect for {occasion}"
    )


def _call_dalle(prompt: str, api_key: str) -> str:
    """
    Call DALL-E 3 (synchronous, run in a thread).
    Returns a hosted image URL string.
    Model: dall-e-3 (the correct, publicly available model).
    """
    import requests

    resp = requests.post(
        "https://api.openai.com/v1/images/generations",
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        json={
            "model":   "dall-e-3",
            "prompt":  prompt,
            "n":       1,
            "size":    "1024x1024",
            "quality": "standard",
        },
        timeout=60,
    )

    if resp.status_code != 200:
        raise RuntimeError(f"DALL-E {resp.status_code}: {resp.text[:300]}")

    return resp.json()["data"][0]["url"]


def _call_stability(prompt: str, api_key: str) -> str:
    """
    Call Stability AI core (synchronous, run in a thread).
    Returns a base64 data URI: data:image/jpeg;base64,...
    """
    import requests

    resp = requests.post(
        "https://api.stability.ai/v2beta/stable-image/generate/core",
        headers={
            "Authorization": f"Bearer {api_key}",
            "Accept": "image/*",
        },
        files={
            "prompt":        (None, prompt),
            "output_format": (None, "jpeg"),
            "aspect_ratio":  (None, "2:3"),
        },
        timeout=40,
    )

    if resp.status_code != 200:
        raise RuntimeError(f"Stability AI {resp.status_code}: {resp.text[:300]}")

    encoded = base64.b64encode(resp.content).decode("utf-8")
    return f"data:image/jpeg;base64,{encoded}"


async def _generate_one(prompt: str, occasion: str) -> str:
    """
    Try DALL-E → Stability AI → placeholder.
    Always returns a valid image string — never raises.
    """
    fallback      = PLACEHOLDERS.get(occasion, PLACEHOLDERS["office"])
    openai_key    = os.getenv("OPENAI_API_KEY", "").strip()
    stability_key = os.getenv("STABILITY_API_KEY", "").strip()

    if openai_key:
        try:
            url = await asyncio.to_thread(_call_dalle, prompt, openai_key)
            print(f"[ImageGeneratorTool] DALL-E OK — {url[:60]}...")
            return url
        except Exception as e:
            print(f"[ImageGeneratorTool] DALL-E failed: {e}")

    if stability_key:
        try:
            b64 = await asyncio.to_thread(_call_stability, prompt, stability_key)
            print(f"[ImageGeneratorTool] Stability AI OK — base64 image returned")
            return b64
        except Exception as e:
            print(f"[ImageGeneratorTool] Stability AI failed: {e}")

    print(f"[ImageGeneratorTool] No API key set — using placeholder")
    return fallback


class ImageGeneratorTool:

    async def run(self, inputs: dict, store: DataStore) -> dict:
        request  = inputs.get("_request")
        occasion = getattr(request, "occasion", "office")
        fallback = PLACEHOLDERS.get(occasion, PLACEHOLDERS["office"])

        # ── Read outfits from DataStore ───────────────────────────────────────
        outfit_data = store.by_tool("OutfitRecommendationEngine") or {}
        outfits     = outfit_data.get("outfits", [])

        if not outfits:
            return {"ok": True, "image_url": fallback}

        # ── Build prompts for all outfits ─────────────────────────────────────
        prompts = [
            _build_prompt(
                items    = o.get("items", []),
                category = o.get("category", "fashion"),
                occasion = occasion,
                palette  = o.get("color_palette", "neutral"),
            )
            for o in outfits
        ]

        # ── Generate all images concurrently ──────────────────────────────────
        image_urls = await asyncio.gather(
            *[_generate_one(p, occasion) for p in prompts],
            return_exceptions=True,
        )

        # ── Write image_url back into each outfit dict IN PLACE ───────────────
        # This is critical: the Executor reads outfits from OutfitRecommendationEngine,
        # so we must mutate the same dict objects that are stored there.
        for i, outfit in enumerate(outfits):
            result = image_urls[i]
            outfit["image_url"] = result if isinstance(result, str) else fallback
            print(f"[ImageGeneratorTool] outfit {outfit.get('id')} → image_url set: {str(outfit['image_url'])[:60]}")

        # Return the first image_url for backwards compatibility
        return {
            "ok":        True,
            "image_url": outfits[0]["image_url"],
        }
