"""
DataStore
---------
A request-scoped in-memory bus.
Tools write their outputs here; later tools read from it.
One DataStore instance is created per API request and discarded afterward.

Example:
    store = DataStore()
    store.write("ShoeVisionAnalyzer", {"shoe_type": "ankle_boot", ...})
    shoe = store.by_tool("ShoeVisionAnalyzer")  # → {"shoe_type": "ankle_boot", ...}
"""


class DataStore:
    def __init__(self):
        self._data: dict[str, dict] = {}

    def write(self, tool_name: str, output: dict):
        """Store a tool's output under its name."""
        self._data[tool_name] = output

    def by_tool(self, tool_name: str, default=None):
        """Retrieve a tool's output. Returns default if not yet written."""
        return self._data.get(tool_name, default)

    def all(self) -> dict:
        """Return a copy of all stored outputs."""
        return dict(self._data)
