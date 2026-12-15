from decimal import Decimal
from unittest.mock import patch
from services.exceptions import(
    PriceFetchError,
    PriceFetchTimeoutError,
    PriceParseError
)

def test_check_price_endpoint(client):
    # Step 1: Create a product
    response = client.post(
        "/products",
        json={
            "name": "Samsung Monitor",
            "price": 299.99,
            "quantity": 5,
            "product_url": "https://example.com/monitor"
        }
    )

    assert response.status_code == 201
    product_id = response.json()["id"]

    # Step 2: Trigger the price check through FastAPI
    with patch(
        "services.price_checker.fetch_product_price",
    ) as mock_fetch:

        mock_fetch.return_value = Decimal("199.99")

        response = client.post(
            f"/products/{product_id}/check-price"
        )

    # Step 3: Check the same product again
    with patch(
        "services.price_checker.fetch_product_price"
    ) as mock_fetch:

        mock_fetch.return_value = Decimal("199.99")

        response = client.post(
            f"/products/{product_id}/check-price"
        )

    # Step 4: Verify the history
    response = client.get(
        f"/products/{product_id}/history"
    )

    assert response.status_code == 200
    assert len(response.json()) == 2


def test_check_price_product_not_found(client):
    response = client.post(
        "/products/999999/check-price"
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Product not found"



def test_check_price_missing_url(client):
    response = client.post(
        "/products",
        json={
            "name": "Logitech Mouse",
            "price": 69.99,
            "quantity": 10
        }
    )

    assert response.status_code == 201
    product_id = response.json()["id"]

    response = client.post(
        f"/products/{product_id}/check-price"
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Product URL is missing"


def test_check_price_timeout(client):
    # Step 1: Create a product
    response = client.post(
        "/products",
        json={
            "name": "Samsung Monitor",
            "price": 299.99,
            "quantity": 5,
            "product_url": "https://books.toscrape.com/"
        }
    )

    assert response.status_code == 201
    product_id = response.json()["id"]

    # Step 2: Simulate a website timeout
    with patch("services.price_checker.fetch_product_price") as mock_fetch:
        mock_fetch.side_effect = PriceFetchTimeoutError(
            "Website timed out"
        )

        response = client.post(
            f"/products/{product_id}/check-price"
        )

    # Step 3: Verify the API response
    assert response.status_code == 504
    assert response.json()["detail"] == "Website timed out"

def test_check_price_connection_error(client):
    response = client.post(
        "/products",
        json={
            "name": "Samsung Monitor",
            "price": 299.99,
            "quantity": 5,
            "product_url": "https://books.toscrape.com/"
        }
    )

    assert response.status_code == 201
    product_id = response.json()["id"]

    with patch("services.price_checker.fetch_product_price") as mock_fetch:
        mock_fetch.side_effect = PriceFetchError(
            "Failed to fetch price"
        )

        response = client.post(
            f"/products/{product_id}/check-price"
        )

    assert response.status_code ==502
    assert response.json()["detail"] == "Failed to fetch price"

def test_check_price_parse_error(client):
    response = client.post(
        "/products",
        json={
            "name": "Samsung Monitor",
            "price": 299.99,
            "quantity": 5,
            "product_url": "https://books.toscrape.com/"
        }
    )

    assert response.status_code == 201
    product_id = response.json()["id"]

    with patch("services.price_checker.fetch_product_price") as mock_fetch:
        mock_fetch.side_effect = PriceParseError(
            "Failed to extract price"
        )

        response = client.post(
            f"/products/{product_id}/check-price"
        )

    assert response.status_code == 502
    assert response.json()["detail"] == "Failed to extract price"

def test_check_price_failure_preserves_data(client):
    # Step 1: Create a product
    response = client.post(
        "/products",
        json={
            "name": "Samsung Monitor",
            "price": 299.99,
            "quantity": 5,
            "product_url": "https://books.toscrape.com/"
        }
    )

    assert response.status_code == 201
    product_id = response.json()["id"]

    # Step 2: Retrieve original product and history
    response = client.get("products")
    assert response.status_code == 200

    original_product = next(
        product for product in response.json()
        if product["id"] == product_id
    )

    response = client.get(f"/products/{product_id}/history")
    assert response.status_code == 200
    original_history = response.json()

    # Step 3: Simulate a failed price check
    with patch("services.price_checker.fetch_product_price") as mock_fetch:
        mock_fetch.side_effect = PriceFetchError(
            "Failed to fetch price"
        )

        response = client.post(
            f"/products/{product_id}/check-price"
        )

    assert response.status_code == 502

    # Step 4: Verify product remains unchanged
    response = client.get("/products")
    assert response.status_code == 200

    current_product = next(
        product for product in response.json()
        if product["id"] == product_id
    )

    assert current_product == original_product

    # Step 5: Verify price history remains unchanged
    response = client.get(f"/products/{product_id}/history")

    assert response.status_code == 200
    assert response.json() == original_history
