from unittest.mock import MagicMock, patch

import psycopg2


def mock_database():
    connection = MagicMock()
    cursor = connection.cursor.return_value.__enter__.return_value
    return connection, cursor


def test_product_health(product_module):
    client = product_module.app.test_client()

    response = client.get("/health")

    assert response.status_code == 200
    assert response.json["status"] == "healthy"
    assert response.json["service"] == "product"


def test_product_ready(product_module):
    connection, cursor = mock_database()

    with patch.object(
        product_module, "get_db", return_value=connection
    ):
        response = product_module.app.test_client().get("/ready")

    assert response.status_code == 200
    assert response.json["status"] == "ready"
    cursor.execute.assert_called_once_with("SELECT 1")


def test_product_database_unavailable(product_module):
    with patch.object(
        product_module,
        "get_db",
        side_effect=psycopg2.OperationalError("Database unavailable")
    ):
        response = product_module.app.test_client().get("/ready")

    assert response.status_code == 503


def test_get_all_products(product_module):
    connection, cursor = mock_database()

    cursor.fetchall.return_value = [
        {
            "id": 1,
            "name": "Laptop",
            "price": "850.00",
            "stock": 20
        },
        {
            "id": 2,
            "name": "Keyboard",
            "price": "45.00",
            "stock": 100
        }
    ]

    with patch.object(
        product_module, "get_db", return_value=connection
    ):
        response = product_module.app.test_client().get("/products")

    assert response.status_code == 200
    assert len(response.json) == 2
    assert response.json[0]["name"] == "Laptop"


def test_get_existing_product(product_module):
    connection, cursor = mock_database()

    cursor.fetchone.return_value = {
        "id": 1,
        "name": "Laptop",
        "price": "850.00",
        "stock": 20
    }

    with patch.object(
        product_module, "get_db", return_value=connection
    ):
        response = product_module.app.test_client().get("/products/1")

    assert response.status_code == 200
    assert response.json["id"] == 1
    assert response.json["name"] == "Laptop"


def test_get_nonexistent_product(product_module):
    connection, cursor = mock_database()
    cursor.fetchone.return_value = None

    with patch.object(
        product_module, "get_db", return_value=connection
    ):
        response = product_module.app.test_client().get("/products/999")

    assert response.status_code == 404
    assert response.json["error"] == "Product not found"
