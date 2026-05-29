"""
FRIDAY Vector Memory Module -- True Episodic Memory via ChromaDB.

Provides semantic search and high-dimensional vector embeddings for
FRIDAY's interactions, files, and internet research, allowing him to
recall concepts conceptually rather than just by exact keyword.
"""

from __future__ import annotations
import datetime
from pathlib import Path

from smolagents import tool
from friday.utils.logger import get_logger

log = get_logger("vector_memory")

_DB_DIR = Path(__file__).parent.parent.parent / "data" / "chroma_db"

# Lazy initialization of the vector database
_chroma_client = None
_collection = None

def _get_collection():
    global _chroma_client, _collection
    if _collection is None:
        try:
            import chromadb
            from chromadb.config import Settings
            
            _DB_DIR.parent.mkdir(parents=True, exist_ok=True)
            _chroma_client = chromadb.PersistentClient(path=str(_DB_DIR))
            
            # Using the default all-MiniLM-L6-v2 embedding function built into Chroma
            _collection = _chroma_client.get_or_create_collection(
                name="friday_episodic_memory",
                metadata={"hnsw:space": "cosine"}
            )
            log.info("ChromaDB Vector Memory initialized.")
        except ImportError:
            log.error("chromadb is not installed. Run 'pip install chromadb'.")
            raise
    return _collection


@tool
def embed_memory(text: str, category: str = "general", source: str = "user_input") -> str:
    """
    Store a conceptual memory or text snippet in FRIDAY's highly advanced Vector Database.
    Use this to save entire conversations, web pages, or large text blocks so you can recall them conceptually later.

    Args:
        text: The text block or concept to remember.
        category: Broad category (e.g., 'conversation', 'web_research', 'code_snippet').
        source: Where this memory came from.

    Returns:
        Confirmation of vector storage.
    """
    try:
        collection = _get_collection()
        doc_id = f"mem_{datetime.datetime.now().timestamp()}"
        
        collection.add(
            documents=[text],
            metadatas=[{"category": category, "source": source, "timestamp": datetime.datetime.now().isoformat()}],
            ids=[doc_id]
        )
        log.info(f"Vector Memory Stored: {doc_id}")
        return f"Successfully embedded and stored in Vector Database. ID: {doc_id}"
    except Exception as e:
        return f"Vector embedding error: {e}"


@tool
def semantic_search(query: str, n_results: int = 3, category: str = None) -> str:
    """
    Search FRIDAY's Episodic Vector Memory using semantic similarity (meaning), not just exact keywords.
    Use this to recall past concepts, conversations, or research that is conceptually related to the user's current request.

    Args:
        query: The semantic concept or question to search for.
        n_results: The number of related memories to return (default 3, max 5).
        category: (Optional) Limit search to a specific category.

    Returns:
        The top most semantically similar memories found.
    """
    try:
        collection = _get_collection()
        
        where_clause = None
        if category:
            where_clause = {"category": category}
            
        results = collection.query(
            query_texts=[query],
            n_results=min(n_results, 5),
            where=where_clause
        )
        
        documents = results.get("documents", [[]])[0]
        distances = results.get("distances", [[]])[0]
        metadatas = results.get("metadatas", [[]])[0]
        
        if not documents:
            return f"No conceptually related memories found for: '{query}'"
            
        response = [f"Semantic Search Results for: '{query}'"]
        response.append("═" * 50)
        
        for doc, dist, meta in zip(documents, distances, metadatas):
            similarity = round((1.0 - dist) * 100, 1) # Approximation for cosine dist
            cat = meta.get("category", "unknown")
            ts = meta.get("timestamp", "")[:10]
            
            response.append(f"[{ts}] [{cat.upper()}] (Relevance: {similarity}%)\nContent: {doc}\n")
            
        return "\n".join(response)
    except Exception as e:
        return f"Semantic search error: {e}"


@tool
def index_massive_file_context(file_path: str, category: str = "document_ingest") -> str:
    """
    RAG Ingestion: Ingests a massive text file, source code file, or log file conceptually inside the workspace.
    Splits the text into clean semantic chunks with overlapping boundaries, generates vector embeddings, and stores
    them in ChromaDB episodic memory. This allows FRIDAY to query massive files and databases easily and cheaply.

    Args:
        file_path: Relative or absolute path to the file to index.
        category: Broad category for filter retrieval (e.g. 'documentation', 'code_base').

    Returns:
        A report summarizing total characters read, chunk size, and number of indexed chunks.
    """
    try:
        from friday.executor.tools.filesystem import _is_safe_path
        
        path = Path(file_path).resolve()
        if not _is_safe_path(path):
            return f"Error: Access denied. File path must be inside the project root."

        if not path.exists():
            return f"Error: File not found: {path}"
        if not path.is_file():
            return f"Error: Path is not a file: {path}"

        content = path.read_text(encoding="utf-8", errors="replace")
        total_chars = len(content)

        # Basic semantic text splitter: 1000 characters, 100 character overlap
        chunk_size = 1000
        overlap = 100
        chunks = []
        
        start = 0
        while start < total_chars:
            end = min(start + chunk_size, total_chars)
            chunks.append(content[start:end])
            if end == total_chars:
                break
            start += chunk_size - overlap

        if not chunks:
            return f"Error: The file is empty."

        collection = _get_collection()
        doc_ids = [f"rag_{path.name}_{i}_{datetime.datetime.now().timestamp()}" for i in range(len(chunks))]
        metadatas = [
            {
                "category": category,
                "source": path.name,
                "chunk_index": i,
                "timestamp": datetime.datetime.now().isoformat()
            }
            for i in range(len(chunks))
        ]

        # Ingest in batches of 100 to prevent Chroma batch size limit errors
        batch_size = 100
        for i in range(0, len(chunks), batch_size):
            batch_chunks = chunks[i:i+batch_size]
            batch_ids = doc_ids[i:i+batch_size]
            batch_metas = metadatas[i:i+batch_size]
            collection.add(
                documents=batch_chunks,
                metadatas=batch_metas,
                ids=batch_ids
            )

        log.info(f"RAG Ingestion completed for {path.name}: {len(chunks)} chunks indexed.")
        return (
            f"RAG Ingestion Success!\n"
            f"File: {path.name}\n"
            f"Total Characters: {total_chars}\n"
            f"Total Semantic Chunks: {len(chunks)}\n"
            f"ChromaDB Collection: friday_episodic_memory\n"
            f"Category Filter: {category}"
        )
    except Exception as e:
        return f"RAG ingestion failure: {e}"

