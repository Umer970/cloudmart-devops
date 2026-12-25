import os
from contextlib import closing

import requests
import psycopg2
from psycopg2.extras import RealDictCursor
from flask import Flask, jsonify, request
from prometheus_flask_exporter import PrometheusMetrics

app = Flask(__name__)
metrics = PrometheusMetrics(app)

PRODUCT_URL = os.getenv(
    "PRODUCT_URL", "http://product:5001"
)


def get_db():
    return psycopg2.connect(
        host=os.getenv("DB_HOST", "postgres"),
        port=os.getenv("DB_PORT", "5432"),
        database=os.getenv("DB_NAME", "cloudmart"),
        user=os.getenv("DB_USER", "cloudmart"),
        password=os.environ["DB_PASSWORD"],
        connect_timeout=5
    )


@app.get("/health")
def health():
    return jsonify(status="healthy", service="order")


@app.get("/ready")
def ready():
    try:
        with closing(get_db()) as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT 1")
        return jsonify(status="ready")
    except psycopg2.Error:
        return jsonify(status="unavailable"), 503


@app.get("/orders")
def orders():
    with closing(get_db()) as conn:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute("""
                SELECT orders.*, products.name AS product_name
                FROM orders
                JOIN products ON products.id = orders.product_id
                ORDER BY orders.id DESC
            """)
            rows = cur.fetchall()

    return jsonify(rows)


@app.post("/orders")
def create_order():
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify(error="Invalid JSON"), 400

    product_id = data.get("product_id")
    quantity = data.get("quantity")
    customer = data.get("customer_name", "")

    if (
        type(product_id) is not int
        or product_id <= 0
        or type(quantity) is not int
        or quantity <= 0
        or not isinstance(customer, str)
        or not customer.strip()
        or len(customer.strip()) > 100
    ):
        return jsonify(error="Invalid order details"), 400

    try:
        response = requests.get(
            f"{PRODUCT_URL}/products/{product_id}",
            timeout=5
        )

        if response.status_code == 404:
            return jsonify(error="Product not found"), 404

        response.raise_for_status()

    except requests.RequestException:
        return jsonify(error="Product service unavailable"), 503

    try:
        with closing(get_db()) as conn:
            with conn:
                with conn.cursor(cursor_factory=RealDictCursor) as cur:

                    cur.execute("""
                        SELECT price, stock
                        FROM products
                        WHERE id = %s
                        FOR UPDATE
                    """, (product_id,))

                    product = cur.fetchone()

                    if not product:
                        return jsonify(error="Product not found"), 404

                    if product["stock"] < quantity:
                        return jsonify(error="Insufficient stock"), 409

                    total = product["price"] * quantity

                    cur.execute("""
                        INSERT INTO orders
                        (product_id, customer_name, quantity, total_price)
                        VALUES (%s, %s, %s, %s)
                        RETURNING id, total_price, created_at
                    """, (
                        product_id,
                        customer.strip(),
                        quantity,
                        total
                    ))

                    order = cur.fetchone()

                    cur.execute("""
                        UPDATE products
                        SET stock = stock - %s
                        WHERE id = %s
                    """, (quantity, product_id))

        return jsonify(
            message="Order created successfully",
            order=order
        ), 201

    except psycopg2.Error:
        app.logger.exception("Database operation failed")
        return jsonify(error="Database operation failed"), 503


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5002)
