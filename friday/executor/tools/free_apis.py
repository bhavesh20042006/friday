"""
FRIDAY Free APIs Module -- Zero-cost API integrations for expanded capabilities.

All APIs here are completely free, no key required:
  - Open-Meteo: Professional weather forecasts
  - CoinGecko: Real-time cryptocurrency prices
  - REST Countries: Country data and facts
  - Open Library: Book search and metadata
  - NASA APOD: Astronomy picture of the day
  - PokeAPI: Pokemon data (for fun demos)
  - IP-API: Geolocation by IP
  - JokeAPI: Programming and general jokes
  - NumbersAPI: Interesting number facts
  - QuoteAPI: Inspirational quotes
"""

from __future__ import annotations
import json

from smolagents import tool


@tool
def get_detailed_weather(city: str, days: int = 7) -> str:
    """
    Get a detailed weather forecast using the free Open-Meteo API (no key needed).
    Returns temperature, wind speed, precipitation probability, and UV index.

    Args:
        city: City name (e.g. "Delhi", "Mumbai", "New York")
        days: Number of forecast days (1-16, default 7)

    Returns:
        Detailed weather forecast as a formatted string.
    """
    try:
        import httpx

        # First geocode the city name
        geo_res = httpx.get(
            "https://geocoding-api.open-meteo.com/v1/search",
            params={"name": city, "count": 1, "language": "en"},
            timeout=10,
        )
        geo_data = geo_res.json()
        if not geo_data.get("results"):
            return f"Could not find location: {city}"

        loc = geo_data["results"][0]
        lat, lon = loc["latitude"], loc["longitude"]
        tz = loc.get("timezone", "auto")

        # Get forecast
        wx_res = httpx.get(
            "https://api.open-meteo.com/v1/forecast",
            params={
                "latitude": lat,
                "longitude": lon,
                "daily": "temperature_2m_max,temperature_2m_min,precipitation_sum,windspeed_10m_max,uv_index_max,precipitation_probability_max",
                "current_weather": True,
                "timezone": tz,
                "forecast_days": min(days, 16),
            },
            timeout=10,
        )
        wx = wx_res.json()
        current = wx.get("current_weather", {})
        daily = wx.get("daily", {})

        result = (
            f"Weather for {loc['name']}, {loc.get('country', '')}:\n"
            f"Currently: {current.get('temperature')}°C, Wind: {current.get('windspeed')} km/h\n\n"
            f"{'Day':<12} {'Max':>6} {'Min':>6} {'Rain':>8} {'Wind':>10} {'UV':>5}\n"
            f"{'-'*52}\n"
        )
        dates = daily.get("time", [])
        for i, date in enumerate(dates):
            result += (
                f"{date:<12} "
                f"{daily['temperature_2m_max'][i]:>5.1f}° "
                f"{daily['temperature_2m_min'][i]:>5.1f}° "
                f"{daily['precipitation_sum'][i]:>6.1f}mm "
                f"{daily['windspeed_10m_max'][i]:>8.0f}km/h "
                f"UV{daily['uv_index_max'][i]:>3.0f}\n"
            )
        return result
    except Exception as e:
        return f"Weather fetch error: {e}"


@tool
def get_crypto_prices(coins: str = "bitcoin,ethereum,dogecoin") -> str:
    """
    Get real-time cryptocurrency prices using the free CoinGecko API (no key needed).

    Args:
        coins: Comma-separated coin IDs (e.g. "bitcoin,ethereum,solana,cardano")

    Returns:
        Current prices, 24h change, market cap, and volume.
    """
    try:
        import httpx
        coin_list = [c.strip().lower() for c in coins.split(",")]
        res = httpx.get(
            "https://api.coingecko.com/api/v3/coins/markets",
            params={
                "vs_currency": "usd",
                "ids": ",".join(coin_list),
                "order": "market_cap_desc",
                "per_page": 10,
                "price_change_percentage": "24h",
            },
            timeout=15,
        )
        data = res.json()
        if not data:
            return f"No data found for: {coins}"

        result = "Crypto Market Prices (USD):\n"
        result += f"{'Coin':<15} {'Price':>12} {'24h%':>8} {'Market Cap':>16}\n"
        result += "-" * 55 + "\n"
        for coin in data:
            change = coin.get("price_change_percentage_24h") or 0
            sign = "+" if change >= 0 else ""
            result += (
                f"{coin['name']:<15} "
                f"${coin['current_price']:>11,.4f} "
                f"{sign}{change:>6.2f}% "
                f"${coin['market_cap']:>14,.0f}\n"
            )
        return result
    except Exception as e:
        return f"Crypto fetch error: {e}"


@tool
def get_country_info(country: str) -> str:
    """
    Get detailed information about any country using the free REST Countries API.

    Args:
        country: Country name (e.g. "India", "Japan", "Brazil")

    Returns:
        Capital, population, currency, languages, flag, and more.
    """
    try:
        import httpx
        res = httpx.get(
            f"https://restcountries.com/v3.1/name/{country}",
            timeout=10,
        )
        data = res.json()
        if not data or isinstance(data, dict):
            return f"No country found: {country}"
        c = data[0]
        langs = ", ".join(c.get("languages", {}).values())
        currencies = ", ".join(
            f"{v['name']} ({v.get('symbol','')})"
            for v in c.get("currencies", {}).values()
        )
        return (
            f"Country: {c['name']['common']} ({c['name']['official']})\n"
            f"Capital: {', '.join(c.get('capital', ['N/A']))}\n"
            f"Region: {c.get('region')} / {c.get('subregion')}\n"
            f"Population: {c.get('population', 0):,}\n"
            f"Area: {c.get('area', 0):,.0f} km²\n"
            f"Languages: {langs}\n"
            f"Currency: {currencies}\n"
            f"Timezones: {', '.join(c.get('timezones', []))}\n"
            f"Calling Code: +{', +'.join(c.get('idd', {}).get('suffixes', []))}\n"
        )
    except Exception as e:
        return f"Country fetch error: {e}"


@tool
def search_books(query: str, limit: int = 5) -> str:
    """
    Search for books using the free Open Library API (millions of books, no key needed).

    Args:
        query: Book title, author, or topic to search for
        limit: Number of results to return (default 5)

    Returns:
        Book titles, authors, publication year, and Open Library links.
    """
    try:
        import httpx
        res = httpx.get(
            "https://openlibrary.org/search.json",
            params={"q": query, "limit": limit, "fields": "title,author_name,first_publish_year,key,isbn"},
            timeout=10,
        )
        data = res.json()
        docs = data.get("docs", [])
        if not docs:
            return f"No books found for: {query}"

        result = f"Open Library results for '{query}':\n\n"
        for i, book in enumerate(docs, 1):
            authors = ", ".join(book.get("author_name", ["Unknown"])[:3])
            year = book.get("first_publish_year", "N/A")
            url = f"https://openlibrary.org{book.get('key', '')}"
            result += f"{i}. {book.get('title', 'Unknown')}\n"
            result += f"   Author: {authors} | Year: {year}\n"
            result += f"   Link: {url}\n\n"
        return result
    except Exception as e:
        return f"Book search error: {e}"


@tool
def get_nasa_picture_of_the_day() -> str:
    """
    Get NASA's Astronomy Picture of the Day with explanation (completely free, no key).

    Returns:
        Title, date, explanation, and URL of the image.
    """
    try:
        import httpx
        res = httpx.get(
            "https://api.nasa.gov/planetary/apod",
            params={"api_key": "DEMO_KEY"},
            timeout=10,
        )
        data = res.json()
        return (
            f"NASA Astronomy Picture of the Day:\n"
            f"Title: {data.get('title')}\n"
            f"Date: {data.get('date')}\n"
            f"URL: {data.get('url')}\n\n"
            f"Explanation:\n{data.get('explanation', 'No explanation available.')}"
        )
    except Exception as e:
        return f"NASA APOD error: {e}"


@tool
def get_inspirational_quote() -> str:
    """
    Get a random inspirational or philosophical quote (free, no key needed).

    Returns:
        A random quote with author name.
    """
    try:
        import httpx
        res = httpx.get("https://zenquotes.io/api/random", timeout=10)
        data = res.json()
        if data:
            q = data[0]
            return f'"{q["q"]}"\n— {q["a"]}'
        return "Could not fetch a quote at this time."
    except Exception as e:
        return f"Quote fetch error: {e}"


@tool
def get_ip_location(ip_address: str = "") -> str:
    """
    Get geolocation information for an IP address (free, no key needed).
    If no IP is provided, returns info for the current machine's public IP.

    Args:
        ip_address: IP address to look up (leave empty for current machine's IP)

    Returns:
        Country, city, ISP, timezone, and coordinates.
    """
    try:
        import httpx
        target = ip_address.strip() if ip_address.strip() else ""
        url = f"http://ip-api.com/json/{target}" if target else "http://ip-api.com/json/"
        res = httpx.get(url, timeout=10)
        data = res.json()
        if data.get("status") == "fail":
            return f"Could not look up IP: {data.get('message')}"
        return (
            f"IP Location: {data.get('query')}\n"
            f"Country: {data.get('country')} ({data.get('countryCode')})\n"
            f"Region: {data.get('regionName')}\n"
            f"City: {data.get('city')}\n"
            f"ZIP: {data.get('zip')}\n"
            f"ISP: {data.get('isp')}\n"
            f"Timezone: {data.get('timezone')}\n"
            f"Coordinates: {data.get('lat')}, {data.get('lon')}"
        )
    except Exception as e:
        return f"IP lookup error: {e}"
