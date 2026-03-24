"""
SupervisorTool
--------------
Weighted quality gate. Combines:
  - Outfit compatibility score from Pinecone (40%)
  - Reflection verdict from ReflectionTool (60%)

Returns APPROVED or REJECTED with a directive for the Planner on retry.
"""
from agent.data_store import DataStore

PASS_THRESHOLD = 0.65


class SupervisorTool:
    async def run(self, inputs: dict, store: DataStore) -> dict:
        outfit     = store.by_tool("OutfitRecommendationEngine") or {}
        reflection = store.by_tool("ReflectionTool") or {}

        outfits = outfit.get("outfits", [])
        if not outfits:
            return {
                "ok":       True,
                "verdict":  "REJECTED",
                "score":    0.0,
                "directive": "No outfits were generated. Try a different occasion or season.",
            }

        # Compatibility score from vector similarity (0–1)
        compat_score = float(outfits[0].get("compatibility_score", 0.7))

        # Reflection verdict → numeric score
        verdict_map    = {"APPROVE": 1.0, "WARN": 0.6, "REJECT": 0.0}
        reflect_verdict = reflection.get("verdict", "APPROVE")
        reflect_score   = verdict_map.get(reflect_verdict, 0.7)

        # Weighted combination
        weighted = (compat_score * 0.4) + (reflect_score * 0.6)

        if weighted >= PASS_THRESHOLD:
            return {
                "ok":       True,
                "verdict":  "APPROVED",
                "score":    round(weighted, 3),
                "threshold": PASS_THRESHOLD,
                "directive": "",
            }
        else:
            directive = reflection.get("directive", "")
            if not directive:
                directive = (
                    "The outfit did not meet quality standards. "
                    "Try adjusting formality or colour palette."
                )
            return {
                "ok":        True,
                "verdict":   "REJECTED",
                "score":     round(weighted, 3),
                "threshold": PASS_THRESHOLD,
                "directive": directive,
            }
