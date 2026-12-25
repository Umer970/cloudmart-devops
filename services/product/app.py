import os
from contextlib import closing

import psycopg2
from psycopg2.extras import RealDictCursor
from flask import Flask, jsonify
from prometheus_flask_exporter import PrometheusMetrics

app = Flask(__name__)
metrics = PrometheusMetrics(app)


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
    return jsonify(status="healthy", service="product")


@app.get("/ready")
def ready():
    try:
        with closing(get_db()) as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT 1")
        return jsonify(status="ready")
    except psycopg2.Error:
        return jsonify(status="unavailable"), 503


@app.get("/products")
def products():
    with closing(get_db()) as conn:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute("SELECT * FROM products ORDER BY id")
            rows = cur.fetchall()
    return jsonify(rows)


@app.get("/products/<int:product_id>")
def product(product_id):
    with closing(get_db()) as conn:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                "SELECT * FROM products WHERE id = %s",
                (product_id,)
            )
            row = cur.fetchone()

    if row is None:
        return jsonify(error="Product not found"), 404

    return jsonify(row)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5001)
