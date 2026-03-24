"""
Executor
--------
Runs a Plan produced by the Planner.

Key behaviours:
  • Serial steps run one at a time in order.
  • Parallel steps (parallel=True, same depends_on) run together with asyncio.gather().
  • If SupervisorTool returns REJECTED, re-plans and retries (max MAX_RETRIES times).
  • After MAX_RETRIES, returns the best attempt anyway (best-effort mode).
  • Non-critical tools (ProductSearchTool, OutfitLedgerTool) use on_failure="skip",
    so a Serpapi or Hedera outage never blocks the user from seeing their outfit.
"""

import asyncio
from agent.data_store import DataStore
from agent.schemas import Plan, PlanStep
from agent.registry import TOOL_REGISTRY

MAX_RETRIES = 2


class Executor:
    def __init__(self, planner=None):
        # Planner injected to avoid circular import; set after construction
        self.planner = planner

    async def execute(self, plan: Plan, request, user_id: str) -> dict:
        """
        Run the plan and return a merged result dict.

        Args:
            plan     : Plan from Planner.plan()
            request  : original API request object
            user_id  : current user ID

        Returns dict with keys: outfits, products_by_item, tx_id, ...
        """
        store = DataStore()
        retry_count = 0

        while retry_count <= MAX_RETRIES:
            groups = self._group_steps(plan.steps)
            supervisor_result = None

            for group in groups:
                if len(group) == 1:
                    # ── Serial step ───────────────────────────────────────────
                    step = group[0]
                    result = await self._run_step(step, store, request, user_id)
                    store.write(step.tool, result)
                    if step.tool == "SupervisorTool":
                        supervisor_result = result
                else:
                    # ── Parallel group ────────────────────────────────────────
                    tasks   = [self._run_step(s, store, request, user_id) for s in group]
                    results = await asyncio.gather(*tasks, return_exceptions=True)
                    for step, result in zip(group, results):
                        if isinstance(result, Exception):
                            if step.on_failure == "abort":
                                raise result
                            store.write(step.tool, {"skipped": True, "error": str(result)})
                        else:
                            store.write(step.tool, result)

            # ── Supervisor retry loop ─────────────────────────────────────────
            if supervisor_result and supervisor_result.get("verdict") == "REJECTED":
                retry_count += 1
                if retry_count > MAX_RETRIES:
                    break   # best-effort: return whatever we have
                if self.planner:
                    directive = supervisor_result.get("directive", "")
                    plan = await self.planner.plan(request, user_id, directive=directive)
                continue

            break   # APPROVED or no supervisor — exit loop

        # ── Merge outputs ──────────────────────────────────────────────────────
        outfit_data = store.by_tool("OutfitRecommendationEngine") or {}
        products    = store.by_tool("ProductSearchTool") or {}
        ledger      = store.by_tool("OutfitLedgerTool") or {}

        return {
            **outfit_data,
            "products_by_item": products.get("products_by_item", {}),
            "tx_id":            ledger.get("tx_id"),
            "explorer_url":     ledger.get("explorer_url"),
        }

    async def _run_step(self, step: PlanStep, store: DataStore, request, user_id: str) -> dict:
        """Look up the tool by name and run it with a timeout."""
        tool = TOOL_REGISTRY.get(step.tool)
        if not tool:
            if step.on_failure == "skip":
                return {"skipped": True, "error": f"Tool '{step.tool}' not found"}
            raise ValueError(f"Tool '{step.tool}' not found in registry")

        inputs = {**step.inputs, "_user_id": user_id, "_request": request}
        try:
            return await asyncio.wait_for(
                tool.run(inputs, store),
                timeout=step.timeout_ms / 1000,
            )
        except asyncio.TimeoutError:
            if step.on_failure == "skip":
                return {"skipped": True, "error": f"Tool '{step.tool}' timed out"}
            raise
        except Exception as exc:
            if step.on_failure == "skip":
                return {"skipped": True, "error": str(exc)}
            raise

    @staticmethod
    def _group_steps(steps: list) -> list:
        """
        Groups consecutive parallel steps with the same depends_on together.
        Serial steps are in their own single-element group.

        Example:
          [step5(parallel), step6(parallel), step7(serial)]
          → [[step5, step6], [step7]]
        """
        groups = []
        i = 0
        while i < len(steps):
            s = steps[i]
            if s.parallel:
                group = [s]
                j = i + 1
                while (j < len(steps)
                       and steps[j].parallel
                       and steps[j].depends_on == s.depends_on):
                    group.append(steps[j])
                    j += 1
                groups.append(group)
                i = j
            else:
                groups.append([s])
                i += 1
        return groups
