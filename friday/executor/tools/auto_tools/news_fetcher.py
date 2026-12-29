from smolagents import tool
import requests
import xml.etree.ElementTree as ET

@tool
def fetch_global_news_headlines(rss_url: str = "https://feeds.bbci.co.uk/news/world/rss.xml", max_results: int = 5) -> str:
    """Fetch and parse real-time global news headlines from an RSS feed.

    Args:
        rss_url: The URL of the RSS feed.
        max_results: Maximum number of headlines to return.
    """
    try:
        response = requests.get(rss_url, timeout=10)
        response.raise_for_status()
        root = ET.fromstring(response.content)
        items = root.findall('.//item')
        headlines = []
        for item in items[:max_results]:
            title = item.find('title')
            link = item.find('link')
            title_text = title.text if title is not None else "No Title"
            link_text = link.text if link is not None else ""
            headlines.append(f"- {title_text} | {link_text}")
        if not headlines:
            return "No headlines found."
        return "\n".join(headlines)
    except Exception as e:
        return f"Error: {str(e)}"
