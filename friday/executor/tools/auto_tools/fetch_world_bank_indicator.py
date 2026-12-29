from smolagents import tool
import requests

@tool
def fetch_world_bank_indicator(country: str, indicator: str) -> str:
    """Queries the public World Bank API to fetch real-time global economic indicator data for macroeconomic analysis.

    Args:
        country: ISO country code (e.g., 'USA', 'CHN', 'IND', 'GBR').
        indicator: World Bank indicator code (e.g., 'NY.GDP.MKTP.CD' for GDP, 'FP.CPI.TOTL.ZG' for inflation).
    """
    url = f"http://api.worldbank.org/v2/country/{country}/indicator/{indicator}?format=json"
    try:
        response = requests.get(url, timeout=10)
        data = response.json()
        if len(data) > 1 and data[1]:
            return str(data[1][:5]) # return recent 5 records
        return f"No data found for country {country} and indicator {indicator}."
    except Exception as e:
        return f"Error fetching World Bank data: {str(e)}"
