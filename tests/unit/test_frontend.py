from unittest.mock import MagicMock, patch

import requests


def mock_response(data, status=200):
    response = MagicMock()
    response.status_code = status
    response.json.return_value = data
    return response


def test_frontend_homepage(frontend_module):
    response = frontend_module.app.test_client().get("/")

    assert response.status_code == 200
    assert b"CloudMart" in response.data


def test_frontend_health(frontend_module):
    response = frontend_module.app.test_client().get("/health")

    assert response.status_code == 200
    assert response.json["service"] == "frontend"


def test_frontend_products(frontend_module):
    products = [
        {"id": 1, "name": "Laptop", "stock": 20}
    ]

    with patch.object(
        frontend_module.requests,
        "get",
        return_value=mock_response(products)
    ):
        response = frontend_module.app.test_client().get(
            "/api/products"
        )

    assert response.status_code == 200
    assert response.json[0]["name"] == "Laptop"


def test_frontend_orders(frontend_module):
    orders = [
        {"id": 1, "customer_name": "Test Customer"}
    ]

    with patch.object(
        frontend_module.requests,
        "get",
        return_value=mock_response(orders)
    ):
        response = frontend_module.app.test_client().get(
            "/api/orders"
        )

    assert response.status_code == 200
    assert len(response.json) == 1


def test_frontend_submit_order(frontend_module):
    payload = {
        "product_id": 1,
        "customer_name": "Test Customer",
        "quantity": 2
    }

    with patch.object(
        frontend_module.requests,
        "post",
        return_value=mock_response(
            {"message": "Order created successfully"}, 201
        )
    ) as mocked_post:
        response = frontend_module.app.test_client().post(
            "/api/orders", json=payload
        )

    assert response.status_code == 201
    mocked_post.assert_called_once_with(
        f"{frontend_module.ORDER_URL}/orders",
        json=payload,
        timeout=10
    )


def test_frontend_product_service_failure(frontend_module):
    with patch.object(
        frontend_module.requests,
        "get",
        side_effect=requests.ConnectionError("Unavailable")
    ):
        response = frontend_module.app.test_client().get(
            "/api/products"
        )

    assert response.status_code == 503


def test_frontend_order_service_failure(frontend_module):
    with patch.object(
        frontend_module.requests,
        "get",
        side_effect=requests.ConnectionError("Unavailable")
    ):
        response = frontend_module.app.test_client().get(
            "/api/orders"
        )

    assert response.status_code == 503


def test_frontend_submit_order_failure(frontend_module):
    with patch.object(
        frontend_module.requests,
        "post",
        side_effect=requests.ConnectionError("Unavailable")
    ):
        response = frontend_module.app.test_client().post(
            "/api/orders",
            json={
                "product_id": 1,
                "quantity": 2,
                "customer_name": "Test"
            }
        )

    assert response.status_code == 503
