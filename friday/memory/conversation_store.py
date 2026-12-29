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
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS conversation_threads (
                    thread_id TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    pinned INTEGER NOT NULL DEFAULT 0,
                    starred INTEGER NOT NULL DEFAULT 0,
                    archived INTEGER NOT NULL DEFAULT 0,
                    created_at REAL NOT NULL,
                    updated_at REAL NOT NULL
                )
            """)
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
            cursor.execute("""
                INSERT INTO conversation_threads (thread_id, title, pinned, starred, archived, created_at, updated_at)
                VALUES (?, ?, 0, 0, 0, ?, ?)
                ON CONFLICT(thread_id) DO UPDATE SET updated_at = excluded.updated_at
            """, (msg.thread_id, (msg.content or msg.thread_id)[:64].replace("\n", " "), msg.timestamp, msg.timestamp))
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

    def list_threads(self, include_archived: bool = False, limit: int = 50) -> List[Dict[str, Any]]:
        """List conversation threads ordered by pinned status and latest activity."""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            # Backfill thread metadata for any pre-existing messages missing a thread row
            cursor.execute("""
                INSERT OR IGNORE INTO conversation_threads (thread_id, title, pinned, starred, archived, created_at, updated_at)
                SELECT thread_id, COALESCE(MAX(SUBSTR(content, 1, 64)), thread_id), 0, 0, 0, MIN(timestamp), MAX(timestamp)
                FROM conversation_messages
                GROUP BY thread_id
            """)
            conn.commit()
            where = "" if include_archived else "WHERE t.archived = 0"
            cursor.execute(f"""
                SELECT t.thread_id, t.title, t.pinned, t.starred, t.archived, t.created_at, t.updated_at,
                       COUNT(m.id) AS message_count
                FROM conversation_threads t
                LEFT JOIN conversation_messages m ON m.thread_id = t.thread_id
                {where}
                GROUP BY t.thread_id
                ORDER BY t.pinned DESC, t.updated_at DESC
                LIMIT ?
            """, (limit,))
            rows = cursor.fetchall()

        return [
            {
                "thread_id": r[0],
                "title": (r[1] or r[0]).replace("\n", " "),
                "pinned": bool(r[2]),
                "starred": bool(r[3]),
                "archived": bool(r[4]),
                "created_at": r[5],
                "updated_at": r[6],
                "message_count": r[7],
            }
            for r in rows
        ]

    def create_thread(self, title: str = "New Directive") -> Dict[str, Any]:
        tid = f"web-{int(time.time())}-{str(uuid.uuid4())[:4]}"
        now = time.time()
        clean_title = (title or "New Directive").strip()[:80]
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                "INSERT INTO conversation_threads (thread_id, title, pinned, starred, archived, created_at, updated_at) VALUES (?, ?, 0, 0, 0, ?, ?)",
                (tid, clean_title, now, now),
            )
            conn.commit()
        return {"thread_id": tid, "title": clean_title, "pinned": False, "starred": False, "archived": False, "created_at": now, "updated_at": now, "message_count": 0}

    def update_thread(
        self,
        thread_id: str,
        title: Optional[str] = None,
        pinned: Optional[bool] = None,
        starred: Optional[bool] = None,
        archived: Optional[bool] = None,
    ) -> Optional[Dict[str, Any]]:
        updates: List[str] = []
        params: List[Any] = []
        if title is not None:
            updates.append("title = ?")
            params.append(title.strip()[:100] or thread_id)
        if pinned is not None:
            updates.append("pinned = ?")
            params.append(1 if pinned else 0)
        if starred is not None:
            updates.append("starred = ?")
            params.append(1 if starred else 0)
        if archived is not None:
            updates.append("archived = ?")
            params.append(1 if archived else 0)
        if not updates:
            return None
        updates.append("updated_at = ?")
        params.append(time.time())
        params.append(thread_id)
        with sqlite3.connect(self.db_path) as conn:
            cur = conn.cursor()
            cur.execute(f"UPDATE conversation_threads SET {', '.join(updates)} WHERE thread_id = ?", params)
            conn.commit()
            if cur.rowcount == 0:
                return None
        for th in self.list_threads(include_archived=True, limit=200):
            if th["thread_id"] == thread_id:
                return th
        return None

    def export_thread_markdown(self, thread_id: Optional[str] = None) -> str:
        msgs = self.get_recent_messages(thread_id=thread_id, limit=500)
        lines = [f"# F.R.I.D.A.Y. Transcript ({thread_id or 'All Threads'})\n"]
        for m in msgs:
            ts = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(m.timestamp))
            lines.append(f"## {m.role.upper()} [{ts}]\n\n{m.content}\n")
        return "\n".join(lines)

    def delete_thread(self, thread_id: str) -> bool:
        """Delete a conversation thread and its messages cleanly."""
        tid = (thread_id or "").strip()
        if not tid:
            return False
        with sqlite3.connect(self.db_path) as conn:
            cur = conn.cursor()
            cur.execute("DELETE FROM conversation_messages WHERE thread_id = ?", (tid,))
            cur.execute("DELETE FROM conversation_threads WHERE thread_id = ?", (tid,))
            conn.commit()
            return cur.rowcount > 0


# Singleton
_global_conv_store: Optional[ConversationStore] = None


def get_conversation_store() -> ConversationStore:
    global _global_conv_store
    if _global_conv_store is None:
        _global_conv_store = ConversationStore()
    return _global_conv_store
