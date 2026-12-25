#!/usr/bin/env bash

set -euo pipefail

NAMESPACE="devops-lab"

echo "===== POST-DEPLOYMENT SMOKE TEST ====="

kubectl exec -i -n "$NAMESPACE" deployment/frontend -- \
python - <<'PY'
import json
import urllib.request

BASE_URL = "http://frontend:5000"

def get_json(path):
    with urllib.request.urlopen(
        BASE_URL + path, timeout=15
    ) as response:
        if response.status != 200:
            raise RuntimeError(
                f"{path}: HTTP {response.status}"
            )
        return json.load(response)

health = get_json("/health")
assert health["status"] == "healthy"
print("PASS: Frontend health check")

products = get_json("/api/products")
assert isinstance(products, list)
assert len(products) > 0
print(f"PASS: Product catalogue ({len(products)} products)")

orders = get_json("/api/orders")
assert isinstance(orders, list)
print(f"PASS: Order history ({len(orders)} orders)")

print("All Kubernetes smoke tests passed.")
PY

echo "===== DATABASE CONNECTIVITY ====="

kubectl exec -n "$NAMESPACE" deployment/postgres -- \
    pg_isready -U cloudmart -d cloudmart

echo "===== PERSISTED ORDERS ====="

kubectl exec -n "$NAMESPACE" deployment/postgres -- \
    psql -U cloudmart -d cloudmart \
    -c 'SELECT COUNT(*) AS persisted_orders FROM orders;'

echo "===== APPLICATION RESOURCE STATUS ====="

kubectl get pods -n "$NAMESPACE"

echo "Deployment verification completed successfully."
