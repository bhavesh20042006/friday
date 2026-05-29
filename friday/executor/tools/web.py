"""
FRIDAY Web Tools — Web search and page fetching for SmolAgents.
"""

from __future__ import annotations

from smolagents import tool


@tool
def web_search(query: str) -> str:
    """
    Search the web using DuckDuckGo and return results.

    Args:
        query: The search query string.

    Returns:
        Search results with titles, URLs, and snippets.
    """
    try:
        from duckduckgo_search import DDGS

        results = []
        with DDGS() as ddgs:
            for r in ddgs.text(query, max_results=5):
                results.append(f"Title: {r['title']}\nURL: {r['href']}\nSnippet: {r['body']}\n")

        if not results:
            return f"No results found for: {query}"

        return f"Search results for '{query}':\n\n" + "\n---\n".join(results)

    except ImportError:
        return "Error: duckduckgo-search package not installed. Install with: pip install duckduckgo-search"
    except Exception as e:
        return f"Search error: {e}"


@tool
def fetch_webpage(url: str) -> str:
    """
    Fetch the content of a webpage and return it as text.

    Args:
        url: The URL of the webpage to fetch.

    Returns:
        The text content of the webpage (HTML stripped).
    """
    try:
        import requests
        from html.parser import HTMLParser

        response = requests.get(url, timeout=10, headers={
            "User-Agent": "FRIDAY-AI/0.1 (AI Assistant)"
        })
        response.raise_for_status()

        # Simple HTML to text conversion
        class TextExtractor(HTMLParser):
            def __init__(self):
                super().__init__()
                self.text_parts = []
                self._skip = False

            def handle_starttag(self, tag, attrs):
                if tag in ("script", "style", "noscript"):
                    self._skip = True

            def handle_endtag(self, tag):
                if tag in ("script", "style", "noscript"):
                    self._skip = False

            def handle_data(self, data):
                if not self._skip:
                    text = data.strip()
                    if text:
                        self.text_parts.append(text)

        extractor = TextExtractor()
        extractor.feed(response.text)
        text = "\n".join(extractor.text_parts)

        # Truncate if too long
        if len(text) > 10000:
            text = text[:10000] + "\n\n... (truncated)"

        return f"Content from {url}:\n\n{text}"

    except Exception as e:
        return f"Error fetching {url}: {e}"
