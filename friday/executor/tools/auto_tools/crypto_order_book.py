from smolagents import tool
import requests

@tool
def get_crypto_order_book(symbol: str, exchange: str = "binance") -> str:
    """Fetch real-time cryptocurrency order book depth for advanced market data analysis.

    Args:
        symbol: Trading pair symbol, e.g., 'BTCUSDT' or 'ETHUSDT'.
        exchange: Exchange name, default is 'binance'.
    """
    try:
        if exchange.lower() == "binance":
            url = f"https://api.binance.com/api/v3/depth?symbol={symbol.upper()}&limit=20"
            response = requests.get(url, timeout=10)
            data = response.json()
            if "code" in data:
                return f"Error from exchange: {data.get('msg', 'Unknown error')}"
            return str(data)
        else:
            return f"Exchange {exchange} is currently not supported."
    except Exception as e:
        return f"Failed to fetch order book: {str(e)}"
