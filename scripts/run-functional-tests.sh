#!/usr/bin/env bash

set -euo pipefail

cd "$(dirname "$0")/.."

export TEST_UID="$(id -u)"
export TEST_GID="$(id -g)"

if [[ -z "${DB_PASSWORD:-}" ]]; then
    export DB_PASSWORD="$(openssl rand -hex 24)"
fi

mkdir -p reports/functional/screenshots

rm -f reports/functional/junit.xml
rm -f reports/functional/report.html
rm -f reports/functional/screenshots/*.png

COMPOSE=(
    docker compose
    -p cloudmart-functional
    -f compose.yaml
    -f compose.functional.yaml
)

cleanup() {
    "${COMPOSE[@]}" logs --no-color \
        > reports/functional/compose.log 2>&1 || true

    "${COMPOSE[@]}" down \
        --volumes \
        --remove-orphans || true
}

trap cleanup EXIT

echo "Preparing isolated testing environment..."

"${COMPOSE[@]}" down --volumes --remove-orphans

echo "Building Selenium testing image..."

"${COMPOSE[@]}" build functional-tests

echo "Starting application services..."

"${COMPOSE[@]}" up -d --wait \
    --wait-timeout 180 \
    postgres product order frontend

echo "Executing functional tests..."

"${COMPOSE[@]}" run --rm --no-deps functional-tests

echo "Functional testing completed successfully."
