import os
import json
import time
import hashlib
from typing import List, Dict, Any, Optional
from jarvis.core.config import settings


class MemoryManager:
    """Multi-tiered memory manager for Jarvis.
    
    Uses ChromaDB when available; automatically falls back to an embedded
    JSON-persisted semantic memory store to guarantee zero-crash execution.
    """

    def __init__(self, persist_directory: Optional[str] = None):
        self.persist_directory = persist_directory or settings.MEMORY_DIR
        os.makedirs(self.persist_directory, exist_ok=True)
        self.use_chroma = False
        self.chroma_client = None
        self.collection = None

        try:
            import importlib
            chromadb = importlib.import_module("chromadb")
            self.chroma_client = chromadb.PersistentClient(path=self.persist_directory)
            self.collection = self.chroma_client.get_or_create_collection(name="jarvis_memory")
            self.use_chroma = True
        except (ImportError, ModuleNotFoundError):
            # Fallback to local JSON store
            self.fallback_file = os.path.join(self.persist_directory, "memory_store.json")
            self._load_fallback()

    def _load_fallback(self):
        self.fallback_entries: List[Dict[str, Any]] = []
        if os.path.exists(self.fallback_file):
            try:
                with open(self.fallback_file, "r", encoding="utf-8") as f:
                    self.fallback_entries = json.load(f)
            except Exception:
                self.fallback_entries = []

    def _save_fallback(self):
        try:
            with open(self.fallback_file, "w", encoding="utf-8") as f:
                json.dump(self.fallback_entries, f, indent=2)
        except Exception:
            pass

    def store(self, user_input: str, assistant_response: str, category: str = "conversation"):
        """Stores an interaction with timestamp and metadata."""
        if not user_input.strip() or not assistant_response.strip():
            return

        doc = f"User: {user_input.strip()}\nJarvis: {assistant_response.strip()}"
        doc_id = hashlib.sha256(f"{doc}_{time.time()}".encode("utf-8")).hexdigest()[:16]

        if self.use_chroma and self.collection:
            try:
                self.collection.add(
                    documents=[doc],
                    metadatas=[{"category": category, "timestamp": time.time()}],
                    ids=[doc_id]
                )
                return
            except Exception:
                # If chroma fails, use fallback
                pass

        # Fallback store
        self.fallback_entries.append({
            "id": doc_id,
            "document": doc,
            "category": category,
            "timestamp": time.time(),
            "tokens": set(user_input.lower().split() + assistant_response.lower().split())
        })
        self._save_fallback()

    def retrieve(self, query: str, n_results: int = 3) -> List[str]:
        """Retrieves relevant past interactions based on a query."""
        if not query.strip():
            return []

        if self.use_chroma and self.collection:
            try:
                results = self.collection.query(
                    query_texts=[query],
                    n_results=n_results
                )
                if results and results.get("documents") and len(results["documents"]) > 0:
                    return results["documents"][0]
            except Exception:
                pass

        # Fallback: simple token overlap / Jaccard similarity
        query_tokens = set(query.lower().split())
        if not query_tokens or not hasattr(self, "fallback_entries") or not self.fallback_entries:
            return []

        scored = []
        for entry in self.fallback_entries:
            entry_tokens = entry.get("tokens", set())
            if not isinstance(entry_tokens, set):
                entry_tokens = set(entry_tokens)
            overlap = len(query_tokens.intersection(entry_tokens))
            if overlap > 0:
                jaccard = overlap / len(query_tokens.union(entry_tokens))
                scored.append((jaccard, entry["document"]))

        scored.sort(key=lambda x: x[0], reverse=True)
        return [doc for _, doc in scored[:n_results]]

    def clear(self):
        """Clears stored memory."""
        if self.use_chroma and self.collection:
            try:
                self.chroma_client.delete_collection("jarvis_memory")
                self.collection = self.chroma_client.get_or_create_collection(name="jarvis_memory")
            except Exception:
                pass
        self.fallback_entries = []
        self._save_fallback()
