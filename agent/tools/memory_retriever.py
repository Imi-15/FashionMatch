"""
MemoryRetrieverTool
-------------------
Returns empty profile. No Redis or PostgreSQL required to run locally.
"""
from agent.data_store import DataStore


class MemoryRetrieverTool:
    async def run(self, inputs: dict, store: DataStore) -> dict:
        return {
            "ok":            True,
            "user_profile":  {},
            "session_cache": {},
            "profile_stale": False,
        }
