"""
FRIDAY Internet Tools -- Full unrestricted internet access for SmolAgents.

Capabilities:
  - Advanced web search (DuckDuckGo, Google)
  - Full webpage scraping with BeautifulSoup
  - REST API calls (GET, POST, PUT, DELETE)
  - File download from any URL
  - YouTube transcript extraction
  - Wikipedia lookup
  - News search
  - Image download
"""

from __future__ import annotations

import json
import os
from pathlib import Path

from smolagents import tool


@tool
def advanced_web_search(query: str, num_results: int = 10) -> str:
    """
    Search the web using DuckDuckGo with expanded results.

    Args:
        query: The search query.
        num_results: Number of results to return (max 20).

    Returns:
        Detailed search results with titles, URLs, and snippets.
    """
    try:
        from duckduckgo_search import DDGS

        results = []
        with DDGS() as ddgs:
            for r in ddgs.text(query, max_results=min(num_results, 20)):
                results.append(
                    f"Title: {r['title']}\n"
                    f"URL: {r['href']}\n"
                    f"Snippet: {r['body']}"
                )

        if not results:
            return f"No results found for: {query}"

        return f"Search results for '{query}' ({len(results)} results):\n\n" + "\n\n---\n\n".join(results)

    except ImportError:
        return "Error: duckduckgo-search not installed. Run: pip install duckduckgo-search"
    except Exception as e:
        return f"Search error: {e}"


@tool
def search_news(query: str, num_results: int = 5) -> str:
    """
    Search for recent news articles.

    Args:
        query: News search query.
        num_results: Number of results.

    Returns:
        Recent news articles with titles, dates, and sources.
    """
    try:
        from duckduckgo_search import DDGS

        results = []
        with DDGS() as ddgs:
            for r in ddgs.news(query, max_results=min(num_results, 15)):
                results.append(
                    f"Title: {r.get('title', 'N/A')}\n"
                    f"Source: {r.get('source', 'N/A')}\n"
                    f"Date: {r.get('date', 'N/A')}\n"
                    f"URL: {r.get('url', 'N/A')}\n"
                    f"Snippet: {r.get('body', 'N/A')}"
                )

        if not results:
            return f"No news found for: {query}"

        return f"News for '{query}':\n\n" + "\n\n---\n\n".join(results)

    except Exception as e:
        return f"News search error: {e}"


@tool
def scrape_webpage(url: str, extract: str = "text") -> str:
    """
    Scrape a webpage and extract its content. Full internet access.

    Args:
        url: The URL to scrape.
        extract: What to extract: "text" (all text), "links" (all links),
                 "tables" (HTML tables), "all" (everything).

    Returns:
        The extracted content from the webpage.
    """
    import requests

    try:
        response = requests.get(url, timeout=15, headers={
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        })
        response.raise_for_status()
        html = response.text

        try:
            from bs4 import BeautifulSoup
            soup = BeautifulSoup(html, "html.parser")

            # Remove script and style elements
            for tag in soup(["script", "style", "noscript", "nav", "footer"]):
                tag.decompose()

            if extract == "text":
                text = soup.get_text(separator="\n", strip=True)
                # Clean up excessive newlines
                lines = [line.strip() for line in text.splitlines() if line.strip()]
                content = "\n".join(lines)

            elif extract == "links":
                links = []
                for a in soup.find_all("a", href=True):
                    text = a.get_text(strip=True)
                    href = a["href"]
                    if href.startswith("http"):
                        links.append(f"  {text}: {href}")
                content = f"Links found ({len(links)}):\n" + "\n".join(links[:100])

            elif extract == "tables":
                tables_data = []
                for i, table in enumerate(soup.find_all("table")):
                    rows = []
                    for tr in table.find_all("tr"):
                        cells = [td.get_text(strip=True) for td in tr.find_all(["td", "th"])]
                        rows.append(" | ".join(cells))
                    tables_data.append(f"Table {i+1}:\n" + "\n".join(rows))
                content = "\n\n".join(tables_data) if tables_data else "No tables found."

            else:  # "all"
                content = soup.get_text(separator="\n", strip=True)

        except ImportError:
            # Fallback without BeautifulSoup
            from html.parser import HTMLParser
            class Extractor(HTMLParser):
                def __init__(self):
                    super().__init__()
                    self.parts = []
                    self._skip = False
                def handle_starttag(self, tag, attrs):
                    if tag in ("script", "style"):
                        self._skip = True
                def handle_endtag(self, tag):
                    if tag in ("script", "style"):
                        self._skip = False
                def handle_data(self, data):
                    if not self._skip and data.strip():
                        self.parts.append(data.strip())
            ext = Extractor()
            ext.feed(html)
            content = "\n".join(ext.parts)

        # Truncate very long content
        if len(content) > 30000:
            content = content[:30000] + "\n\n... (truncated, total length: " + str(len(content)) + ")"

        return f"Content from {url}:\n\n{content}"

    except Exception as e:
        return f"Error scraping {url}: {e}"


@tool
def make_api_request(url: str, method: str = "GET", headers_json: str = "{}", body_json: str = "{}") -> str:
    """
    Make a REST API request to any URL. Full internet access.

    Args:
        url: The API endpoint URL.
        method: HTTP method: GET, POST, PUT, DELETE, PATCH.
        headers_json: JSON string of headers (e.g., '{"Authorization": "Bearer xxx"}').
        body_json: JSON string of request body for POST/PUT/PATCH.

    Returns:
        The API response with status code and body.
    """
    import requests

    try:
        headers = json.loads(headers_json) if headers_json else {}
        body = json.loads(body_json) if body_json and method in ("POST", "PUT", "PATCH") else None

        response = requests.request(
            method=method.upper(),
            url=url,
            headers=headers,
            json=body,
            timeout=30,
        )

        result = [
            f"Status: {response.status_code}",
            f"Headers: {dict(response.headers)}",
        ]

        try:
            result.append(f"Body (JSON):\n{json.dumps(response.json(), indent=2)}")
        except Exception:
            body_text = response.text[:10000]
            result.append(f"Body (Text):\n{body_text}")

        return "\n".join(result)

    except Exception as e:
        return f"API request error: {e}"


@tool
def download_file(url: str, save_path: str) -> str:
    """
    Download a file from any URL and save it locally.

    Args:
        url: The URL of the file to download.
        save_path: Local path to save the file.

    Returns:
        Confirmation with file size.
    """
    import requests

    try:
        response = requests.get(url, stream=True, timeout=60, headers={
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"
        })
        response.raise_for_status()

        path = Path(save_path)
        path.parent.mkdir(parents=True, exist_ok=True)

        total = 0
        with open(path, "wb") as f:
            for chunk in response.iter_content(chunk_size=8192):
                f.write(chunk)
                total += len(chunk)

        if total < 1024:
            size_str = f"{total} B"
        elif total < 1024 * 1024:
            size_str = f"{total/1024:.1f} KB"
        else:
            size_str = f"{total/(1024*1024):.1f} MB"

        return f"Downloaded {url} -> {path} ({size_str})"

    except Exception as e:
        return f"Download error: {e}"


@tool
def lookup_wikipedia(topic: str) -> str:
    """
    Look up a topic on Wikipedia and return a summary.

    Args:
        topic: The topic to search for.

    Returns:
        Wikipedia article summary.
    """
    import requests

    try:
        response = requests.get(
            "https://en.wikipedia.org/api/rest_v1/page/summary/" + topic.replace(" ", "_"),
            timeout=10,
        )

        if response.status_code == 200:
            data = response.json()
            return (
                f"Wikipedia: {data.get('title', topic)}\n\n"
                f"{data.get('extract', 'No summary available.')}\n\n"
                f"URL: {data.get('content_urls', {}).get('desktop', {}).get('page', 'N/A')}"
            )
        else:
            return f"Wikipedia article not found for: {topic}"

    except Exception as e:
        return f"Wikipedia error: {e}"


@tool
def get_weather(city: str) -> str:
    """
    Get current weather for a city using wttr.in (no API key needed).

    Args:
        city: City name (e.g., "New Delhi", "Mumbai").

    Returns:
        Current weather information.
    """
    import requests

    try:
        response = requests.get(
            f"https://wttr.in/{city}?format=j1",
            timeout=10,
        )
        response.raise_for_status()
        data = response.json()

        current = data.get("current_condition", [{}])[0]
        area = data.get("nearest_area", [{}])[0]

        location = area.get("areaName", [{}])[0].get("value", city)
        temp_c = current.get("temp_C", "N/A")
        feels_like = current.get("FeelsLikeC", "N/A")
        humidity = current.get("humidity", "N/A")
        desc = current.get("weatherDesc", [{}])[0].get("value", "N/A")
        wind = current.get("windspeedKmph", "N/A")

        return (
            f"Weather in {location}:\n"
            f"  Condition: {desc}\n"
            f"  Temperature: {temp_c}C (feels like {feels_like}C)\n"
            f"  Humidity: {humidity}%\n"
            f"  Wind: {wind} km/h"
        )

    except Exception as e:
        return f"Weather error: {e}"


@tool
def get_current_datetime() -> str:
    """
    Get the current date, time, and timezone.

    Returns:
        Current date and time information.
    """
    from datetime import datetime
    import locale

    now = datetime.now()
    return (
        f"Current Date & Time:\n"
        f"  Date: {now.strftime('%A, %B %d, %Y')}\n"
        f"  Time: {now.strftime('%I:%M:%S %p')}\n"
        f"  ISO: {now.isoformat()}\n"
        f"  Timezone: {now.astimezone().tzname()}"
    )


@tool
def query_multiple_ais(question: str) -> str:
    """
    Ask the same question to multiple AI models (Claude, GPT-4o, Gemini, etc.)
    and get a synthesized best answer from all of them combined.

    This uses FRIDAY's Multi-AI Consensus Engine to aggregate responses
    from all available AI providers for maximum accuracy.

    Args:
        question: The question to ask all AI models.

    Returns:
        A synthesized answer combining the best insights from all models.
    """
    from friday.brain.multi_ai import get_multi_ai_engine

    engine = get_multi_ai_engine()
    result = engine.query_all_sync(question)

    output = [
        f"Multi-AI Consensus (queried {result.models_queried} models, "
        f"{result.models_succeeded} responded, {result.total_latency:.1f}s):",
        "",
        f"SYNTHESIZED ANSWER:\n{result.final_answer}",
        "",
        "--- Individual Responses ---",
    ]

    for resp in result.individual_responses:
        status = "OK" if resp.success else f"FAILED: {resp.error}"
        output.append(f"\n[{resp.model}] ({resp.latency:.1f}s, {status}):")
        if resp.success:
            output.append(resp.content[:500])

    return "\n".join(output)
