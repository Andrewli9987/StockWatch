import requests

from decimal import Decimal
from urllib.parse import urlparse
from services.price_parser import extract_price
from services.exceptions import (
    PriceFetchError,
    PriceFetchTimeoutError,
    PriceParseError
)

def fetch_product_price(product_url: str) -> Decimal:
    # Step 1: Validate the URL
    if not product_url:
        raise ValueError("Product URL is required")

    parsed_url = urlparse(product_url)

    # For now, support only our practice website
    if (
        parsed_url.scheme != "https"
        or parsed_url.hostname != "books.toscrape.com"
        or parsed_url.username is not None
        or parsed_url.password is not None
        or parsed_url.port is not None
    ):
        raise ValueError("Unsupported product URL")

    # Step 2: Retrieve the website

    try:
        response = requests.get(
            product_url,
            timeout = 10,
            allow_redirects=False
        )
        response.raise_for_status()

    # Step 3: Handle HTTP errors
    except requests.exceptions.Timeout as e:
        raise PriceFetchTimeoutError("Website timed out") from e

    except requests.exceptions.RequestException as e:
        raise PriceFetchError("Failed to fetch price") from e

    # Step 4: Set the response encoding
    response.encoding = "utf-8"

    # Step 5: Extract the price
    try:
        return extract_price(response.text)

    except ValueError as e:
        raise PriceParseError("Failed to extract price") from e

    response.encoding = "utf-8"

    try:
        return extract_price(response.text)

    except ValueError as e:
        raise PriceFetchError("Failed to extract price") from e

