"""
Planner
-------
Returns a fixed hardcoded execution plan.
No Groq API needed to run locally.
"""
from agent.schemas import Plan, PlanStep


class Planner:
    async def plan(self, request, user_id: str, directive: str = "") -> Plan:
        steps = [
            PlanStep(step=1, tool="MemoryRetriever",            purpose="Load user profile",      depends_on=[],  parallel=False, critical=False, timeout_ms=5000,  on_failure="skip"),
            PlanStep(step=2, tool="ShoeVisionAnalyzer",         purpose="Analyse shoe",            depends_on=[1], parallel=False, critical=True,  timeout_ms=5000,  on_failure="abort"),
            PlanStep(step=3, tool="OutfitRecommendationEngine", purpose="Find matching outfits",    depends_on=[2], parallel=False, critical=True,  timeout_ms=5000,  on_failure="abort"),
            PlanStep(step=4, tool="OutfitImageGenerator",       purpose="Generate outfit image",    depends_on=[3], parallel=False, critical=False, timeout_ms=90000, on_failure="skip"),  # 90s — DALL-E needs time
            PlanStep(step=5, tool="ReflectionTool",             purpose="Quality check outfit",     depends_on=[3], parallel=False, critical=False, timeout_ms=10000, on_failure="skip"),
            PlanStep(step=6, tool="SupervisorTool",             purpose="Final approval gate",      depends_on=[5], parallel=False, critical=False, timeout_ms=5000,  on_failure="skip"),
            PlanStep(step=7, tool="ProductSearchTool",          purpose="Find shoppable products",  depends_on=[6], parallel=True,  critical=False, timeout_ms=8000,  on_failure="skip"),
            PlanStep(step=8, tool="OutfitLedgerTool",           purpose="Record on Hedera",         depends_on=[6], parallel=True,  critical=False, timeout_ms=5000,  on_failure="skip"),
            PlanStep(step=9, tool="MemoryUpdater",              purpose="Save to memory",           depends_on=[6], parallel=False, critical=False, timeout_ms=5000,  on_failure="skip"),
        ]
        return Plan(steps=steps, planner_directive=directive)
