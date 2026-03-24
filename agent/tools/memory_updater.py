"""
MemoryUpdaterTool
-----------------
No-op for local demo. No Redis or PostgreSQL required.
"""
from agent.data_store import DataStore


class MemoryUpdaterTool:
    async def run(self, inputs: dict, store: DataStore) -> dict:
        return {"ok": True, "updated": True}
