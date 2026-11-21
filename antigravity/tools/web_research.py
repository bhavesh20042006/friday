"""
Live Web Research & Internet Access Tool for Antigravity.
"""

from __future__ import annotations
import requests
from bs4 import BeautifulSoup
from typing import Any, Dict, List
from antigravity.tools.base_tool import BaseTool


class WebResearchTool(BaseTool):
    """Executes live web search and webpage scraping for up-to-date facts."""

    name: str = "web_research"
    description: str = "Search the open web or scrape clean text from a live URL."

    def execute(self, action: str, query: str = "", url: str = "", num_results: int = 4) -> Dict[str, Any]:
        """
        Actions:
          - 'search': search DuckDuckGo / web
          - 'scrape': fetch and parse clean readable text from url
        """
        if action == "search":
            return self._search(query, num_results=num_results)
        elif action == "scrape":
            return self._scrape(url)
        return {"success": False, "error": f"Unknown action: {action}"}

    def _search(self, query: str, num_results: int = 4) -> Dict[str, Any]:
        try:
            # Use ddgs / duckduckgo_search
            try:
                from ddgs import DDGS
                with DDGS() as ddgs:
                    results = list(ddgs.text(query, max_results=num_results))
                    formatted = [{"title": r.get("title"), "href": r.get("href"), "body": r.get("body")} for r in results]
                    return {"success": True, "results": formatted, "count": len(formatted)}
            except Exception:
                from duckduckgo_search import DDGS
                with DDGS() as ddgs:
                    results = list(ddgs.text(query, max_results=num_results))
                    formatted = [{"title": r.get("title"), "href": r.get("href"), "body": r.get("body")} for r in results]
                    return {"success": True, "results": formatted, "count": len(formatted)}
        except Exception as e:
            return {"success": False, "error": f"Search failed: {e}"}

    def _scrape(self, url: str) -> Dict[str, Any]:
        try:
            headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Antigravity/1.0"}
            resp = requests.get(url, headers=headers, timeout=10)
            soup = BeautifulSoup(resp.text, "html.parser")
            # Remove scripts and styles
            for s in soup(["script", "style", "nav", "footer"]):
                s.extract()
            text = " ".join(soup.stripped_strings)
            return {"success": True, "url": url, "text": text[:3000], "length": len(text)}
        except Exception as e:
            return {"success": False, "error": f"Scrape failed: {e}"}
