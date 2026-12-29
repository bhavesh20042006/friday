from smolagents import tool
import requests
import json
from bs4 import BeautifulSoup

@tool
def fetch_cybersecurity_threats(limit: int = 5) -> str:
    """Fetches the latest CISA Known Exploited Vulnerabilities and returns a JSON summary.

    Args:
        limit: Maximum number of vulnerabilities to return.
    """
    url = "https://www.cisa.gov/known-exploited-vulnerabilities-catalog"
    try:
        # Fetch CISA KEV JSON directly if available or scrape
        json_url = "https://www.cisa.gov/sites/default/files/feeds/known_exploited_vulnerabilities.json"
        response = requests.get(json_url, timeout=15)
        if response.status_code == 200:
            data = response.json()
            vulns = data.get("vulnerabilities", [])
            recent = vulns[-limit:] if len(vulns) >= limit else vulns
            return json.dumps(recent, indent=2)
        else:
            return json.dumps({"error": f"Failed to fetch feed, status code {response.status_code}"})
    except Exception as e:
        return json.dumps({"error": str(e)})
