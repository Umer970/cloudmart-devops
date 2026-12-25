from decimal import Decimal
from datetime import datetime
from unittest.mock import MagicMock, patch

import pytest
import requests
import psycopg2


VALID_ORDER = {
    "product_id": 1,
    "customer_name": "Test Customer",
    "quantity": 2
}


def mock_database():
    connection = MagicMock()
    cursor = connection.cursor.return_value.__enter__.return_value
    return connection, cursor


def mock_product_response(status=200):
    response = MagicMock()
    response.status_code = status
    return response


def test_order_health(order_module):
    response = order_module.app.test_client().get("/health")

    assert response.status_code == 200
    assert response.json["service"] == "order"


def test_order_ready(order_module):
    connection, cursor = mock_database()

    with patch.object(
        order_module, "get_db", return_value=connection
    ):
        response = order_module.app.test_client().get("/ready")

    assert response.status_code == 200
    cursor.execute.assert_called_once_with("SELECT 1")


def test_order_database_unavailable(order_module):
    with patch.object(
        order_module,
        "get_db",
        side_effect=psycopg2.OperationalError("Unavailable")
    ):
        response = order_module.app.test_client().get("/ready")

    assert response.status_code == 503


def test_get_orders(order_module):
    connection, cursor = mock_database()

    cursor.fetchall.return_value = [
        {
            "id": 1,
            "customer_name": "Test Customer",
            "product_name": "Laptop",
            "quantity": 2,
            "total_price": "1700.00"
        }
    ]

    with patch.object(
        order_module, "get_db", return_value=connection
    ):
        response = order_module.app.test_client().get("/orders")

    assert response.status_code == 200
    assert len(response.json) == 1


def test_invalid_json(order_module):
    response = order_module.app.test_client().post(
        "/orders",
        data="invalid json",
        content_type="application/json"
    )

    assert response.status_code == 400


@pytest.mark.parametrize("payload", [
    {},
    {"product_id": 1, "quantity": 0, "customer_name": "Test"},
    {"product_id": 1, "quantity": -5, "customer_name": "Test"},
    {"product_id": -1, "quantity": 2, "customer_name": "Test"},
    {"product_id": 1, "quantity": 2, "customer_name": ""},
    {"product_id": 1, "quantity": 2, "customer_name": "   "},
    {"product_id": 1, "quantity": "two", "customer_name": "Test"},
    {"product_id": True, "quantity": 2, "customer_name": "Test"},
    {"product_id": 1, "quantity": 2, "customer_name": "x" * 101}
])
def test_invalid_order_details(order_module, payload):
    response = order_module.app.test_client().post(
        "/orders", json=payload
    )

    assert response.status_code == 400


def test_product_not_found(order_module):
    with patch.object(
        order_module.requests,
        "get",
        return_value=mock_product_response(404)
    ):
        response = order_module.app.test_client().post(
            "/orders", json=VALID_ORDER
        )

    assert response.status_code == 404


def test_product_service_unavailable(order_module):
    with patch.object(
        order_module.requests,
        "get",
        side_effect=requests.ConnectionError("Service unavailable")
    ):
        response = order_module.app.test_client().post(
            "/orders", json=VALID_ORDER
        )

    assert response.status_code == 503


def test_insufficient_stock(order_module):
    connection, cursor = mock_database()

    cursor.fetchone.return_value = {
        "price": Decimal("850.00"),
        "stock": 1
    }

    with patch.object(
        order_module.requests,
        "get",
        return_value=mock_product_response()
    ), patch.object(
        order_module, "get_db", return_value=connection
    ):
        response = order_module.app.test_client().post(
            "/orders", json=VALID_ORDER
        )

    assert response.status_code == 409
    assert response.json["error"] == "Insufficient stock"


def test_successful_order(order_module):
    connection, cursor = mock_database()

    cursor.fetchone.side_effect = [
        {
            "price": Decimal("850.00"),
            "stock": 20
        },
        {
            "id": 1,
            "total_price": Decimal("1700.00"),
            "created_at": datetime(2026, 12, 25)
        }
    ]

    with patch.object(
        order_module.requests,
        "get",
        return_value=mock_product_response()
    ), patch.object(
        order_module, "get_db", return_value=connection
    ):
        response = order_module.app.test_client().post(
            "/orders", json=VALID_ORDER
        )

    assert response.status_code == 201
    assert response.json["order"]["total_price"] == "1700.00"
    assert cursor.execute.call_count == 3

    insert_parameters = cursor.execute.call_args_list[1].args[1]
    update_parameters = cursor.execute.call_args_list[2].args[1]

    assert insert_parameters == (
        1, "Test Customer", 2, Decimal("1700.00")
    )
    assert update_parameters == (2, 1)


def test_database_transaction_failure(order_module):
    with patch.object(
        order_module.requests,
        "get",
        return_value=mock_product_response()
    ), patch.object(
        order_module,
        "get_db",
        side_effect=psycopg2.OperationalError("Database failed")
    ):
        response = order_module.app.test_client().post(
            "/orders", json=VALID_ORDER
        )

    assert response.status_code == 503
