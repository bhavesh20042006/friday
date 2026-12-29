from smolagents import tool
import requests
from bs4 import BeautifulSoup

@tool
def scrape_python_release_notes(version: str) -> str:
    """Scrapes python release notes for a given version and extracts key feature highlights.

    Args:
        version: The Python version string, e.g. '3.12' or '3.13'.
    """
    url = f"https://docs.python.org/release/python-{version}.0/"
    try:
        response = requests.get(url, timeout=10)
        if response.status_code != 200:
            return f"Failed to fetch release notes for version {version}, status code: {response.status_code}"
        
        soup = BeautifulSoup(response.text, 'html.parser')
        # Extract main content headings or summary paragraphs
        paragraphs = soup.find_all('p')
        summary = " ".join([p.get_text() for p in paragraphs[:5]])
        return summary if summary else "No summary paragraphs found."
    except Exception as e:
        return f"Error scraping release notes: {str(e)}"
