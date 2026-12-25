import os
import requests

from flask import Flask, render_template, request, jsonify
from prometheus_flask_exporter import PrometheusMetrics

app = Flask(__name__)
metrics = PrometheusMetrics(app)

PRODUCT_URL = os.getenv(
    "PRODUCT_URL", "http://product:5001"
)

ORDER_URL = os.getenv(
    "ORDER_URL", "http://order:5002"
)


@app.get("/")
def index():
    return render_template("index.html")


@app.get("/health")
def health():
    return jsonify(status="healthy", service="frontend")


@app.get("/api/products")
def products():
    try:
        response = requests.get(
            f"{PRODUCT_URL}/products",
            timeout=5
        )
        return jsonify(response.json()), response.status_code

    except (requests.RequestException, ValueError):
        return jsonify(error="Product service unavailable"), 503


@app.get("/api/orders")
def orders():
    try:
        response = requests.get(
            f"{ORDER_URL}/orders",
            timeout=5
        )
        return jsonify(response.json()), response.status_code

    except (requests.RequestException, ValueError):
        return jsonify(error="Order service unavailable"), 503


@app.post("/api/orders")
def create_order():
    try:
        response = requests.post(
            f"{ORDER_URL}/orders",
            json=request.get_json(silent=True),
            timeout=10
        )
        return jsonify(response.json()), response.status_code

    except (requests.RequestException, ValueError):
        return jsonify(error="Order service unavailable"), 503


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
