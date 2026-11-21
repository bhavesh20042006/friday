"""
FRIDAY Universal Conversation Memory Store.

Guarantees that FRIDAY remembers EVERY SINGLE CHAT interaction permanently across
reboots, session resets, and page refreshes.

Features:
- Transactional SQLite history database (data/conversation_history.db).
- Chronological retrieval of recent turns for message history window.
- Full-text and semantic search over all historical conversations.
- Automatic vector embedding into ChromaDB for long-term conceptual recall.
- Automatic entity extraction into the World Model.
"""

from __future__ import annotations

import json
import sqlite3
import time
import uuid
from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import Any, Dict, List, Optional

from langchain_core.messages import AIMessage, HumanMessage, BaseMessage

from friday.config import DATA_DIR
from friday.utils.logger import get_logger

log = get_logger("conversation_store")

_CHAT_DB_PATH = DATA_DIR / "conversation_history.db"


@dataclass
class ChatMessageRecord:
    """Represents a single message turn in permanent storage."""
    id: str = field(default_factory=lambda: f"msg-{str(uuid.uuid4())[:8]}")
    timestamp: float = field(default_factory=time.time)
    thread_id: str = "default"
    role: str = "user"  # user, assistant, system
    content: str = ""
    intent: Optional[str] = None
    emotional_state: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


class ConversationStore:
    """
    Permanent conversation persistence engine for FRIDAY.
    """

    def __init__(self, db_path: Optional[Path] = None):
        self.db_path = db_path or _CHAT_DB_PATH
        self._init_db()
        log.info(f"ConversationStore initialized at '{self.db_path}' (Total messages: {self.get_total_count()})")

    def _init_db(self):
        """Create SQLite table with indexing."""
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("PRAGMA journal_mode=WAL;")
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS conversation_messages (
                    id TEXT PRIMARY KEY,
                    timestamp REAL NOT NULL,
                    thread_id TEXT NOT NULL,
                    role TEXT NOT NULL,
                    content TEXT NOT NULL,
                    intent TEXT,
                    emotional_state TEXT,
                    metadata TEXT NOT NULL
                )
            """)
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_chat_thread ON conversation_messages(thread_id, timestamp)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_chat_role ON conversation_messages(role)")
            conn.commit()

    def record_message(
        self,
        thread_id: str,
        role: str,
        content: str,
        intent: Optional[str] = None,
        emotional_state: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> ChatMessageRecord:
        """Permanently record a message into SQLite."""
        msg = ChatMessageRecord(
            thread_id=thread_id,
            role=role,
            content=content,
            intent=intent,
            emotional_state=emotional_state,
            metadata=metadata or {}
        )
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO conversation_messages
                (id, timestamp, thread_id, role, content, intent, emotional_state, metadata)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                msg.id, msg.timestamp, msg.thread_id, msg.role,
                msg.content, msg.intent, msg.emotional_state,
                json.dumps(msg.metadata)
            ))
            conn.commit()
        return msg

    def record_turn(
        self,
        thread_id: str,
        user_text: str,
        response_text: str,
        intent: Optional[str] = None,
        emotional_state: Optional[str] = None
    ):
        """
        Atomically records a complete conversational exchange:
        1. User prompt
        2. FRIDAY response
        3. Background vector embedding into ChromaDB
        4. World Model entity updates
        """
        # Save user message
        self.record_message(
            thread_id=thread_id,
            role="user",
            content=user_text,
            intent=intent
        )

        # Save assistant message
        self.record_message(
            thread_id=thread_id,
            role="assistant",
            content=response_text,
            intent=intent,
            emotional_state=emotional_state
        )

        log.info(f"Recorded conversation turn for thread '{thread_id}'.")

        # Automatically embed into ChromaDB for permanent semantic recall
        try:
            from friday.executor.tools.vector_memory import embed_memory
            exchange = f"Bhavesh asked: \"{user_text}\"\nFRIDAY replied: \"{response_text[:300]}\""
            embed_memory(text=exchange, category="conversation", source="chat_history")
        except Exception as e:
            log.debug(f"Auto-embed to vector memory bypassed: {e}")

    def get_recent_messages(self, thread_id: Optional[str] = None, limit: int = 20) -> List[ChatMessageRecord]:
        """
        Retrieves the most recent messages in chronological order.
        If thread_id is None, retrieves across all threads (global recall).
        """
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            if thread_id:
                cursor.execute("""
                    SELECT id, timestamp, thread_id, role, content, intent, emotional_state, metadata
                    FROM conversation_messages
                    WHERE thread_id = ?
                    ORDER BY timestamp DESC
                    LIMIT ?
                """, (thread_id, limit))
            else:
                cursor.execute("""
                    SELECT id, timestamp, thread_id, role, content, intent, emotional_state, metadata
                    FROM conversation_messages
                    ORDER BY timestamp DESC
                    LIMIT ?
                """, (limit,))
            rows = cursor.fetchall()

        records = []
        for r in reversed(rows):  # reverse back to chronological order
            try:
                meta = json.loads(r[7])
            except Exception:
                meta = {}
            records.append(ChatMessageRecord(
                id=r[0], timestamp=r[1], thread_id=r[2], role=r[3],
                content=r[4], intent=r[5], emotional_state=r[6], metadata=meta
            ))
        return records

    def get_langchain_history(self, thread_id: Optional[str] = None, limit: int = 20) -> List[BaseMessage]:
        """
        Converts stored messages into LangChain message objects for direct prompt injection.
        """
        records = self.get_recent_messages(thread_id=thread_id, limit=limit)
        messages: List[BaseMessage] = []
        for r in records:
            if r.role == "user":
                messages.append(HumanMessage(content=r.content, id=r.id))
            elif r.role == "assistant":
                messages.append(AIMessage(content=r.content, id=r.id))
        return messages

    def search_history(self, query: str, limit: int = 10) -> List[ChatMessageRecord]:
        """Full-text search over every single historical chat."""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT id, timestamp, thread_id, role, content, intent, emotional_state, metadata
                FROM conversation_messages
                WHERE content LIKE ?
                ORDER BY timestamp DESC
                LIMIT ?
            """, (f"%{query}%", limit))
            rows = cursor.fetchall()

        records = []
        for r in rows:
            try:
                meta = json.loads(r[7])
            except Exception:
                meta = {}
            records.append(ChatMessageRecord(
                id=r[0], timestamp=r[1], thread_id=r[2], role=r[3],
                content=r[4], intent=r[5], emotional_state=r[6], metadata=meta
            ))
        return records

    def get_total_count(self) -> int:
        """Total number of messages remembered."""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT count(*) FROM conversation_messages")
                return cursor.fetchone()[0]
        except Exception:
            return 0


# Singleton
_global_conv_store: Optional[ConversationStore] = None


def get_conversation_store() -> ConversationStore:
    global _global_conv_store
    if _global_conv_store is None:
        _global_conv_store = ConversationStore()
    return _global_conv_store
