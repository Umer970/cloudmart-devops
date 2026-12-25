#!/usr/bin/env bash

set -euo pipefail

NAMESPACE="devops-lab"

echo "===== DEPLOYMENT READINESS ====="

for SERVICE in postgres product order frontend
do
    kubectl rollout status \
        deployment/"$SERVICE" \
        -n "$NAMESPACE" \
        --timeout=180s
done

echo "===== POST-DEPLOYMENT SMOKE TEST ====="

kubectl exec -i -n "$NAMESPACE" deployment/frontend -- \
python - <<'PY'
import json
import time
import urllib.request
import urllib.error

BASE_URL = "http://frontend:5000"
MAX_ATTEMPTS = 6
RETRY_DELAY = 5
REQUEST_TIMEOUT = 15

def get_json(path, validate):
    for attempt in range(1, MAX_ATTEMPTS + 1):
        try:
            with urllib.request.urlopen(
                BASE_URL + path,
                timeout=REQUEST_TIMEOUT
            ) as response:

                if response.status != 200:
                    raise RuntimeError(
                        f"HTTP {response.status}"
                    )

                data = json.load(response)

                if not validate(data):
                    raise ValueError(
                        "Unexpected response content"
                    )

                return data

        except (
            urllib.error.URLError,
            TimeoutError,
            OSError,
            ValueError,
            RuntimeError
        ) as error:

            print(
                f"Attempt {attempt}/{MAX_ATTEMPTS} "
                f"failed for {path}: {error}",
                flush=True
            )

            if attempt == MAX_ATTEMPTS:
                raise RuntimeError(
                    f"Verification failed for {path}"
                ) from error

            time.sleep(RETRY_DELAY)

health = get_json(
    "/health",
    lambda data: isinstance(data, dict)
    and data.get("status") == "healthy"
)

print("PASS: Frontend health check", flush=True)

products = get_json(
    "/api/products",
    lambda data: isinstance(data, list)
    and len(data) > 0
)

print(
    f"PASS: Product catalogue ({len(products)} products)",
    flush=True
)

orders = get_json(
    "/api/orders",
    lambda data: isinstance(data, list)
)

print(
    f"PASS: Order history ({len(orders)} orders)",
    flush=True
)

print("All Kubernetes smoke tests passed.", flush=True)
PY

echo "===== DATABASE CONNECTIVITY ====="

kubectl exec -n "$NAMESPACE" deployment/postgres -- \
    pg_isready -U cloudmart -d cloudmart

echo "===== PERSISTED ORDERS ====="

kubectl exec -n "$NAMESPACE" deployment/postgres -- \
    psql -U cloudmart -d cloudmart \
    -v ON_ERROR_STOP=1 \
    -c 'SELECT COUNT(*) AS persisted_orders FROM orders;'

echo "===== APPLICATION RESOURCE STATUS ====="

kubectl get pods -n "$NAMESPACE"

echo "Deployment verification completed successfully."
