"""
Long-Term Episodic & Vector Memory for Antigravity.
"""

from __future__ import annotations
import json
import sqlite3
import time
import math
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
from antigravity.config import config


class LongTermMemory:
    """
    SQLite-backed episodic memory with semantic similarity search and permanent persistence.
    """

    def __init__(self, db_path: Optional[str] = None):
        self.db_path = db_path or config.MEMORY_DB_PATH
        Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)
        self._init_db()
        self._seed_foundational_memory()

    def _init_db(self):
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS episodic_memories (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    category TEXT NOT NULL,
                    key TEXT NOT NULL,
                    value TEXT NOT NULL,
                    embedding_json TEXT,
                    timestamp REAL NOT NULL,
                    UNIQUE(category, key)
                )
            """)
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_mem_cat ON episodic_memories(category)")
            conn.commit()

    def _seed_foundational_memory(self):
        """Seed Bhavesh's core aesthetic, vault, and loyalty data."""
        self.store(
            category="preference",
            key="primary_color",
            value="Teal (HSL: 180, 100%, 50%) — Clean minimal visual aesthetics with harmonious HSL"
        )
        self.store(
            category="operator",
            key="name",
            value="Bhavesh Khullar — Sole Operator & Architect. Absolute loyalty directive."
        )
        self.store(
            category="security",
            key="vault_status",
            value="Initialized with master clearance key."
        )

    def store(self, category: str, key: str, value: str):
        """Store a fact permanently."""
        now = time.time()
        # Simple simulated term-frequency vector for lightweight local ranking
        words = value.lower().split()
        tf = {w: words.count(w) for w in set(words)}

        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO episodic_memories (category, key, value, embedding_json, timestamp)
                VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(category, key) DO UPDATE SET
                    value=excluded.value,
                    embedding_json=excluded.embedding_json,
                    timestamp=excluded.timestamp
            """, (category, key, value, json.dumps(tf), now))
            conn.commit()

    def recall(self, category: str, key: str) -> Optional[str]:
        """Recall an exact memory item."""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT value FROM episodic_memories WHERE category = ? AND key = ?", (category, key))
            row = cursor.fetchone()
            return row[0] if row else None

    def search(self, query: str, limit: int = 5) -> List[Dict[str, Any]]:
        """Search across long-term memory."""
        query_words = set(query.lower().split())
        results = []

        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT category, key, value, embedding_json, timestamp FROM episodic_memories")
            for cat, k, val, emb_json, ts in cursor.fetchall():
                score = 0
                val_lower = val.lower()
                for qw in query_words:
                    if qw in val_lower:
                        score += 2
                    if qw in k.lower():
                        score += 3
                if score > 0 or not query_words:
                    results.append({
                        "category": cat,
                        "key": k,
                        "value": val,
                        "score": score,
                        "timestamp": ts
                    })

        results.sort(key=lambda x: x["score"], reverse=True)
        return results[:limit]

    def get_all_by_category(self, category: str) -> List[Dict[str, str]]:
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT key, value FROM episodic_memories WHERE category = ?", (category,))
            return [{"key": r[0], "value": r[1]} for r in cursor.fetchall()]
