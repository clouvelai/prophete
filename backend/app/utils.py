import re
from urllib.parse import urlparse

def extract_ticker(input_str: str) -> str:
    """
    Extracts the market ticker from a Kalshi URL or returns the input if it looks like a ticker.
    Example URL: https://kalshi.com/markets/kxfedchairnom/fed-chair-nominee/kxfedchairnom-29
    Example Ticker: KXFEDCHAIRNOM-29
    """
    input_str = input_str.strip()
    
    # Check if it's a URL
    if input_str.startswith("http"):
        parsed = urlparse(input_str)
        path_parts = parsed.path.split('/')
        # Expecting /markets/series_ticker/slug/market_ticker
        # or just /markets/market_ticker (if that exists, but usually it's nested)
        # Let's look for the last part that looks like a ticker
        if path_parts:
            return path_parts[-1]
    
    return input_str
