"""Shared persistent memory for the crew.

Local prototype: JSON file store (offline, no accounts).
Production: swap in MekoMemoryStore (Meko context layer via MCP),
required by ContextCon. Same interface, so agents do not change.
"""
import json, os, threading
from datetime import datetime, timezone

class MemoryStore:
    def put(self, key, value, author): raise NotImplementedError
    def get(self, key, default=None): raise NotImplementedError
    def all(self): raise NotImplementedError

class JsonMemoryStore(MemoryStore):
    def __init__(self, path):
        self.path = path; self._lock = threading.Lock()
        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
        if not os.path.exists(path):
            self._save({})
    def _load(self):
        with open(self.path, encoding="utf-8") as f: return json.load(f)
    def _save(self, data):
        tmp = self.path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f: json.dump(data, f, ensure_ascii=False, indent=2)
        os.replace(tmp, self.path)
    def put(self, key, value, author):
        with self._lock:
            data = self._load()
            prev = data.get(key)
            history = (prev.get("history", []) + [
                {"value": prev["value"], "author": prev.get("author"),
                 "updated_at": prev.get("updated_at")}]) if prev else []
            data[key] = {"value": value, "author": author, "history": history,
                         "version": (prev.get("version", 1) + 1) if prev else 1,
                         "updated_at": datetime.now(timezone.utc).isoformat()}
            self._save(data)
    def get(self, key, default=None):
        entry = self._load().get(key)
        return entry["value"] if entry else default
    def all(self): return self._load()

class MekoMemoryStore(MemoryStore):
    """Adapter stub for Meko (ContextCon-required context layer).

    Fill in with Meko MCP client after founder approves account creation.
    Never hard-code keys; read them from the environment / secure vault.
    """
    def __init__(self, datapack="voltix-memory-crew"):
        self.datapack = datapack
    def put(self, key, value, author):
        raise NotImplementedError("Connect Meko MCP client here (founder-approved account required).")
    def get(self, key, default=None):
        raise NotImplementedError("Connect Meko MCP client here (founder-approved account required).")
    def all(self):
        raise NotImplementedError("Connect Meko MCP client here (founder-approved account required).")
