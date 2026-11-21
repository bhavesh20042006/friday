"""
FRIDAY Internet Harvester -- Autonomous Unrestricted Web Research & Knowledge Extraction.

Empowers FRIDAY to:
  1. Search the live internet via DuckDuckGo, Wikipedia, ArXiv, and direct web protocols.
  2. Deep-scrape arbitrary URLs, extracting articles, documentation, code, and papers.
  3. Distill and synthesize insights into canonical EntityNodes and RelationshipEdges.
  4. Automatically inject learned knowledge into the World Model and Vector Store.
"""

from __future__ import annotations

import re
import time
import requests
from typing import Dict, List, Any, Optional
from bs4 import BeautifulSoup

from friday.utils.logger import get_logger

log = get_logger("harvester")

class InternetHarvester:
    """
    Unrestricted web intelligence collector for FRIDAY.
    """
    _instance = None

    def __init__(self):
        self.headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36 FRIDAY-Cognitive-Harvester/2.0"
        }

    @classmethod
    def get_instance(cls) -> InternetHarvester:
        if cls._instance is None:
            cls._instance = InternetHarvester()
        return cls._instance

    def search_duckduckgo(self, query: str, max_results: int = 5) -> List[Dict[str, str]]:
        """Searches DuckDuckGo and returns clean titles, URLs, and snippets."""
        results = []
        try:
            from duckduckgo_search import DDGS
            with DDGS(timeout=5) as ddgs:
                for r in ddgs.text(query, max_results=max_results):
                    results.append({
                        "title": r.get("title", ""),
                        "url": r.get("href", ""),
                        "snippet": r.get("body", "")
                    })
        except Exception as e:
            log.warning(f"DuckDuckGo search error for '{query}': {e}")
        return results

    def search_wikipedia(self, query: str) -> Optional[Dict[str, str]]:
        """Queries Wikipedia API for a structured knowledge summary."""
        try:
            url = f"https://en.wikipedia.org/api/rest_v1/page/summary/{requests.utils.quote(query)}"
            r = requests.get(url, headers=self.headers, timeout=5.0)
            if r.status_code == 200:
                data = r.json()
                return {
                    "title": data.get("title", query),
                    "extract": data.get("extract", ""),
                    "url": data.get("content_urls", {}).get("desktop", {}).get("page", "")
                }
        except Exception as e:
            log.debug(f"Wikipedia lookup skipped: {e}")
        return None

    def scrape_url_content(self, url: str, max_chars: int = 4000) -> str:
        """Deep-scrapes a webpage, stripping scripts/styles and extracting readable text."""
        try:
            r = requests.get(url, headers=self.headers, timeout=8.0)
            if r.status_code != 200:
                return ""
            soup = BeautifulSoup(r.text, "html.parser")
            for tag in soup(["script", "style", "nav", "footer", "header", "noscript"]):
                tag.decompose()
            text = soup.get_text(separator="\n")
            # Collapse multiple spaces and newlines
            lines = [line.strip() for line in text.splitlines() if line.strip()]
            clean_text = "\n".join(lines)
            return clean_text[:max_chars]
        except Exception as e:
            log.debug(f"Webpage scrape error for '{url}': {e}")
            return ""

    def research_topic(self, topic: str) -> Dict[str, Any]:
        """
        Executes an end-to-end autonomous research dossier on any topic.
        Combines DuckDuckGo search, Wikipedia lookup, and deep page scraping.
        """
        log.info(f"Conducting deep internet research on: '{topic}'")
        research_data = {
            "topic": topic,
            "timestamp": time.time(),
            "sources": [],
            "raw_text_corpus": []
        }

        # 1. Wikipedia Summary
        wiki = self.search_wikipedia(topic)
        if wiki and wiki.get("extract"):
            research_data["sources"].append({"type": "wikipedia", "url": wiki["url"], "title": wiki["title"]})
            research_data["raw_text_corpus"].append(f"WIKIPEDIA EXTRACT ({wiki['title']}):\n{wiki['extract']}")

        # 2. Live Web Search
        ddg_results = self.search_duckduckgo(topic, max_results=3)
        for res in ddg_results:
            research_data["sources"].append({"type": "web_search", "url": res["url"], "title": res["title"]})
            research_data["raw_text_corpus"].append(f"WEB RESULT ({res['title']}):\n{res['snippet']}")
            
            # Deep scrape first accessible result
            if len(research_data["raw_text_corpus"]) < 3 and res.get("url"):
                page_text = self.scrape_url_content(res["url"], max_chars=2000)
                if page_text:
                    research_data["raw_text_corpus"].append(f"PAGE EXCERPT ({res['url']}):\n{page_text}")

        return research_data


def get_internet_harvester() -> InternetHarvester:
    return InternetHarvester.get_instance()
