"""
ReflectionTool
--------------
Asks a Groq-hosted LLM to act as a senior fashion stylist and critique
the AI-generated outfit before it reaches the user.

The LLM checks for:
  • Colour clashes between outfit items
  • Formality mismatch (e.g. stilettos with gym shorts)
  • Seasonal inappropriateness (e.g. heavy wool in summer)
  • Occasion fit (e.g. ripped jeans for a job interview)
  • Proportion issues for the stated stature
  • Cultural sensitivity

Returns a structured JSON verdict:
  {
    "verdict":   "APPROVE" | "WARN" | "REJECT",
    "issues":    [{"severity": "info"|"warn"|"critical", "description": "..."}],
    "directive": "Plain-English instruction for the Planner if retrying"
  }

If any issue has severity="critical", the verdict is forced to REJECT
regardless of what the LLM says, and the Executor will ask the Planner
to generate a revised outfit.

Model used:  llama-3.3-70b-versatile  (set GROQ_MODEL in .env to override)
"""

import json
import os
from groq import Groq
from agent.data_store import DataStore


REFLECT_SYSTEM = """
You are a senior fashion stylist reviewing an AI-generated outfit recommendation.

Check the outfit for ALL of the following:
  1. Colour harmony — do the items clash?
  2. Formality balance — do the shoe formality and outfit formality match?
  3. Seasonal appropriateness — are the fabrics and layers right for the season?
  4. Occasion fit — is the outfit suitable for the stated occasion?
  5. Proportion — is the silhouette flattering for the stated stature?
  6. Cultural sensitivity — is anything potentially inappropriate?

Respond ONLY with valid JSON. No markdown, no preamble. Format:
{
  "verdict":   "APPROVE" or "WARN" or "REJECT",
  "issues":    [{"severity": "info" or "warn" or "critical", "description": "..."}],
  "directive": "one sentence telling the Planner what to fix if rejecting, else empty string"
}

Use "REJECT" only when there is a critical issue. Use "WARN" for minor problems.
"""


class ReflectionTool:
    def __init__(self):
        self.client = Groq(api_key=os.getenv("GROQ_API_KEY", ""))
        self.model  = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")

    async def run(self, inputs: dict, store: DataStore) -> dict:
        outfit  = store.by_tool("OutfitRecommendationEngine") or {}
        shoe    = store.by_tool("ShoeVisionAnalyzer") or {}
        request = inputs.get("_request")

        user_msg = json.dumps({
            "shoe":    shoe,
            "outfit":  outfit,
            "occasion": getattr(request, "occasion", ""),
            "season":   getattr(request, "season", "all"),
            "stature":  getattr(request, "stature", "all"),
        }, indent=2)

        response = self.client.chat.completions.create(
            model=self.model,
            max_tokens=512,
            temperature=0.2,
            messages=[
                {"role": "system", "content": REFLECT_SYSTEM},
                {"role": "user",   "content": user_msg},
            ],
        )

        raw = response.choices[0].message.content.strip()
        raw = raw.replace("```json", "").replace("```", "").strip()

        try:
            result = json.loads(raw)
        except json.JSONDecodeError:
            # If the model returns malformed JSON, approve and log a warning
            return {"ok": True, "verdict": "WARN", "issues": [
                {"severity": "warn", "description": "ReflectionTool could not parse LLM response — defaulting to WARN"}
            ], "directive": ""}

        # Force REJECT if any issue is critical, regardless of LLM verdict
        has_critical = any(i.get("severity") == "critical" for i in result.get("issues", []))
        if has_critical:
            result["verdict"] = "REJECT"

        return {"ok": True, **result}
