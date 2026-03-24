"""
ShoeVisionTool
--------------
Returns mock shoe data based on the occasion selected by the user.
No ML, no CLIP, no heavy dependencies.
"""
from agent.data_store import DataStore


class ShoeVisionTool:
    async def run(self, inputs: dict, store: DataStore) -> dict:
        request  = inputs.get("_request")
        occasion = getattr(request, "occasion", "office")

        # Map occasion to a shoe profile
        SHOE_PROFILES = {
            "office":  {"shoe_type": "oxford shoe",      "primary_color": "black",  "formality_score": 8, "style_tags": ["formal", "classic"]},
            "date":    {"shoe_type": "ankle boot",        "primary_color": "brown",  "formality_score": 6, "style_tags": ["smart-casual", "boots"]},
            "gala":    {"shoe_type": "black stiletto",    "primary_color": "black",  "formality_score": 10,"style_tags": ["formal", "heels"]},
            "weekend": {"shoe_type": "white sneaker",     "primary_color": "white",  "formality_score": 2, "style_tags": ["casual", "sporty"]},
            "gym":     {"shoe_type": "running shoe",      "primary_color": "grey",   "formality_score": 1, "style_tags": ["casual", "sporty"]},
            "travel":  {"shoe_type": "white sneaker",     "primary_color": "white",  "formality_score": 3, "style_tags": ["casual", "comfortable"]},
        }

        profile = SHOE_PROFILES.get(occasion, SHOE_PROFILES["office"])

        return {
            "ok":              True,
            "shoe_type":       profile["shoe_type"],
            "primary_color":   profile["primary_color"],
            "secondary_color": None,
            "formality_score": profile["formality_score"],
            "style_tags":      profile["style_tags"],
            "confidence":      0.95,
        }
