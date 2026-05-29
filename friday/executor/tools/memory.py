"""
FRIDAY Long-Term Memory Module -- Continuous Learning Framework.

Provides SQLite-backed permanent storage for user preferences, facts,
and historical data. This allows FRIDAY to truly "remember" across reboots.
"""

from __future__ import annotations
import sqlite3
import datetime
from pathlib import Path

from smolagents import tool
from friday.utils.logger import get_logger

log = get_logger("memory")

_DB_FILE = Path(__file__).parent.parent.parent / "data" / "friday_memory.db"

def _init_db():
    """Initialize the memory database and tables if they don't exist."""
    _DB_FILE.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(_DB_FILE))
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS memory_nodes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            category TEXT NOT NULL,
            key TEXT NOT NULL,
            value TEXT NOT NULL,
            timestamp TEXT NOT NULL,
            UNIQUE(category, key)
        )
    ''')
    conn.commit()
    conn.close()

# Initialize immediately
_init_db()


@tool
def remember_fact(category: str, key: str, value: str) -> str:
    """
    Permanently store a fact, user preference, or piece of information in FRIDAY's long-term memory.
    Use this when the user says "remember that I like X" or "save this for later".

    Args:
        category: Broad category (e.g., 'preference', 'project', 'person', 'fact').
        key: The specific identifier or topic (e.g., 'favorite_color', 'Bhavesh_title').
        value: The actual information to remember.

    Returns:
        Confirmation message that the memory is permanently stored.
    """
    try:
        conn = sqlite3.connect(str(_DB_FILE))
        cursor = conn.cursor()
        
        now = datetime.datetime.now().isoformat()
        
        # Upsert logic
        cursor.execute('''
            INSERT INTO memory_nodes (category, key, value, timestamp)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(category, key) DO UPDATE SET
                value=excluded.value,
                timestamp=excluded.timestamp
        ''', (category, key, value, now))
        
        conn.commit()
        conn.close()
        log.info(f"Memory stored: [{category}] {key} = {value}")
        return f"Successfully committed to long-term memory. (Category: {category}, Key: {key})"
    except Exception as e:
        return f"Memory storage error: {e}"


@tool
def recall_facts(category: str = None) -> str:
    """
    Recall all stored memories and facts, optionally filtered by category.
    Use this to retrieve the user's preferences or past stored data.

    Args:
        category: (Optional) The category to filter by (e.g., 'preference'). If empty, retrieves all.

    Returns:
        A formatted list of all stored memories.
    """
    try:
        conn = sqlite3.connect(str(_DB_FILE))
        cursor = conn.cursor()
        
        if category:
            cursor.execute('SELECT category, key, value, timestamp FROM memory_nodes WHERE category=?', (category,))
        else:
            cursor.execute('SELECT category, key, value, timestamp FROM memory_nodes ORDER BY timestamp DESC')
            
        rows = cursor.fetchall()
        conn.close()
        
        if not rows:
            return f"No memories found{' for category: ' + category if category else ''}."
            
        result = ["FRIDAY Long-Term Memory Core:"]
        result.append("═" * 40)
        for cat, k, v, ts in rows:
            # truncate timestamp for cleaner look
            date_str = ts[:10]
            result.append(f"[{date_str}] {cat.upper()} > {k}: {v}")
            
        return "\n".join(result)
    except Exception as e:
        return f"Memory retrieval error: {e}"


@tool
def search_memory(query: str) -> str:
    """
    Search FRIDAY's long-term memory database for a specific keyword in keys or values.

    Args:
        query: The search term to look for.

    Returns:
        Any matching memories found.
    """
    try:
        conn = sqlite3.connect(str(_DB_FILE))
        cursor = conn.cursor()
        
        search_term = f"%{query}%"
        cursor.execute('''
            SELECT category, key, value, timestamp 
            FROM memory_nodes 
            WHERE key LIKE ? OR value LIKE ? OR category LIKE ?
            ORDER BY timestamp DESC
        ''', (search_term, search_term, search_term))
        
        rows = cursor.fetchall()
        conn.close()
        
        if not rows:
            return f"No memories found matching '{query}'."
            
        result = [f"Search Results for '{query}':"]
        for cat, k, v, ts in rows:
            date_str = ts[:10]
            result.append(f"[{date_str}] {cat.upper()} > {k}: {v}")
            
        return "\n".join(result)
    except Exception as e:
        return f"Memory search error: {e}"
