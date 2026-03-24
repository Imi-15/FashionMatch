"""
Tool Registry
-------------
Maps tool name strings (used in the Planner's JSON) to tool instances.
The Executor looks up tools by name from this dict.

To add a new tool:
  1. Create the tool file in tools/ or agent/tools/
  2. Import it here
  3. Add it to TOOL_REGISTRY with the exact name the Planner uses
"""

# ── Core agent tools ──────────────────────────────────────────────────────────
from agent.tools.memory_retriever import MemoryRetrieverTool
from agent.tools.shoe_vision import ShoeVisionTool
from agent.tools.outfit_engine import OutfitEngineTool
from agent.tools.image_generator import ImageGeneratorTool
from agent.tools.inspiration import InspirationTool
from agent.tools.reflection import ReflectionTool
from agent.tools.supervisor import SupervisorTool
from agent.tools.memory_updater import MemoryUpdaterTool

# ── Two new tools (product search + blockchain ledger) ────────────────────────
from tools.product_search_tool import ProductSearchTool
from tools.outfit_ledger_tool import OutfitLedgerTool


TOOL_REGISTRY: dict = {
    # ── Memory ────────────────────────────────────────────────────────────────
    "MemoryRetriever":             MemoryRetrieverTool(),

    # ── Perception ────────────────────────────────────────────────────────────
    "ShoeVisionAnalyzer":          ShoeVisionTool(),

    # ── Recommendation ────────────────────────────────────────────────────────
    "OutfitRecommendationEngine":  OutfitEngineTool(),

    # ── Generation + Inspiration (run in parallel) ────────────────────────────
    "OutfitImageGenerator":        ImageGeneratorTool(),
    "FashionInspirationSearch":    InspirationTool(),

    # ── Quality Control ───────────────────────────────────────────────────────
    "ReflectionTool":              ReflectionTool(),
    "SupervisorTool":              SupervisorTool(),

    # ── Post-approval (run in parallel) ───────────────────────────────────────
    "ProductSearchTool":           ProductSearchTool(),   # ← NEW
    "OutfitLedgerTool":            OutfitLedgerTool(),    # ← NEW

    # ── Persistence ───────────────────────────────────────────────────────────
    "MemoryUpdater":               MemoryUpdaterTool(),
}
