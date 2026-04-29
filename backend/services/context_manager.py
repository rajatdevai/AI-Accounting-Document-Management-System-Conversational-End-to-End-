import json
from typing import List, Dict

# Simple In-Memory Context for Native Windows Mode
# (Replacing Redis for the assignment demo)
_memory_store: Dict[str, List[Dict[str, str]]] = {}

class ContextManager:
    def __init__(self):
        self.window_size = 10

    async def get_history(self, session_id: str) -> List[Dict[str, str]]:
        """Fetches memory from the local dictionary."""
        return _memory_store.get(session_id, [])

    async def add_message(self, session_id: str, role: str, content: str):
        """Adds a message to local memory store."""
        if session_id not in _memory_store:
            _memory_store[session_id] = []
        
        _memory_store[session_id].append({"role": role, "content": content})
        
        # Keep window size
        if len(_memory_store[session_id]) > self.window_size:
            _memory_store[session_id] = _memory_store[session_id][-self.window_size:]

    async def clear_history(self, session_id: str):
        if session_id in _memory_store:
            del _memory_store[session_id]
