
from smolagents import tool
import sqlite3
import os

@tool
def optimize_sqlite_db(db_path: str) -> str:
    """
    Performs VACUUM and ANALYZE on a SQLite database to defragment and optimize indices.
    
    Args:
        db_path: The path to the SQLite database file.
    """
    if not os.path.exists(db_path):
        return f"Error: File {db_path} not found."
    
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # Get initial size
        initial_size = os.path.getsize(db_path)
        
        # Defragmentation
        cursor.execute("VACUUM")
        
        # Index Optimization
        cursor.execute("ANALYZE")
        
        conn.close()
        
        # Get final size
        final_size = os.path.getsize(db_path)
        reduction = initial_size - final_size
        
        return f"Successfully optimized {db_path}. Space saved: {reduction} bytes."
    except Exception as e:
        return f"Failed to optimize {db_path}: {str(e)}"
