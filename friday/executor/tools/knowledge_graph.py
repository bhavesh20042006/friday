"""
FRIDAY Knowledge Graph Module -- STEM Data Retrieval.

Provides Wikipedia integration allowing FRIDAY to traverse and pull
data from the global human knowledge graph.
"""

from __future__ import annotations
from smolagents import tool

@tool
def query_knowledge_graph(topic: str, max_sentences: int = 5) -> str:
    """
    Query the global Wikipedia Knowledge Graph for a specific topic.
    Use this to pull highly accurate, up-to-date STEM information, history, or facts.

    Args:
        topic: The specific subject or entity to search for.
        max_sentences: How detailed the summary should be (default: 5).

    Returns:
        A detailed summary of the topic and related interconnected links.
    """
    try:
        import wikipedia
        
        # Search for the closest matching page
        search_results = wikipedia.search(topic)
        if not search_results:
            return f"Knowledge Graph found no entries for: '{topic}'"
            
        page_title = search_results[0]
        page = wikipedia.page(page_title, auto_suggest=False)
        
        summary = wikipedia.summary(page_title, sentences=max_sentences)
        
        # Get a few related links to show graph connectivity
        links = page.links[:5] if len(page.links) > 0 else []
        
        result = [
            f"Knowledge Graph Node: {page.title}",
            "═" * 40,
            summary,
            "",
            "Connected Nodes (Related Topics):",
            ", ".join(links) if links else "None found."
        ]
        
        return "\n".join(result)
        
    except ImportError:
        return "Error: wikipedia package not installed. Run: pip install wikipedia"
    except wikipedia.exceptions.DisambiguationError as e:
        options = e.options[:5]
        return f"Topic '{topic}' is ambiguous. Did you mean one of these? {', '.join(options)}"
    except wikipedia.exceptions.PageError:
        return f"Knowledge Graph Error: Page not found for '{topic}'"
    except Exception as e:
        return f"Knowledge Graph error: {e}"
