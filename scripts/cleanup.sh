#!/usr/bin/env bash

set -euo pipefail

DELAY="${CLEANUP_DELAY:-60}"
APP_NAMESPACE="devops-lab"
MONITORING_NAMESPACE="monitoring"
RELEASE="cloudmart-monitoring"

cd "$(dirname "$0")/.."

echo "======================================"
echo " CLOUDMART AUTOMATED RESOURCE CLEANUP"
echo "======================================"

date -u

if [[ ! "$DELAY" =~ ^[0-9]+$ ]]; then
    echo "Invalid cleanup delay"
    exit 1
fi

if [[ "${1:-}" != "--execute" ]]; then
    echo "DRY RUN: No resources will be deleted."

    echo "===== APPLICATION RESOURCES ====="
    kubectl get all,pvc -n "$APP_NAMESPACE"

    echo "===== MONITORING RELEASE ====="
    helm list -n "$MONITORING_NAMESPACE"

    echo "===== PROJECT DOCKER IMAGES ====="
    docker images --format '{{.Repository}}:{{.Tag}}' \
        | grep -E '^(cloudmart-|umer131/cloudmart-)' || true

    echo "Dry run completed."
    exit 0
fi

echo "Cleanup will begin in ${DELAY} seconds."

sleep "$DELAY"

echo "===== REMOVING APPLICATION RESOURCES ====="

kubectl delete namespace "$APP_NAMESPACE" \
    --ignore-not-found=true \
    --wait=true \
    --timeout=300s

echo "===== REMOVING MONITORING ====="

if kubectl get namespace "$MONITORING_NAMESPACE" >/dev/null 2>&1; then

    echo "Removing Prometheus before its operator..."

    kubectl delete prometheus         cloudmart-monitoring-kube-prometheus         -n "$MONITORING_NAMESPACE"         --ignore-not-found=true         --wait=true         --timeout=180s

    echo "Prometheus custom resource cleanup completed."

fi


if helm status "$RELEASE" \
    -n "$MONITORING_NAMESPACE" >/dev/null 2>&1; then

    helm uninstall "$RELEASE" \
        -n "$MONITORING_NAMESPACE" \
        --wait --timeout 5m
fi

kubectl delete namespace "$MONITORING_NAMESPACE" \
    --ignore-not-found=true \
    --wait=true \
    --timeout=300s

echo "===== REMOVING PROJECT CONTAINERS ====="

docker ps -aq \
    --filter label=com.docker.compose.project=devops-lab-project \
    | xargs -r docker rm -f

echo "===== REMOVING PROJECT IMAGES ====="

docker images --format '{{.Repository}}:{{.Tag}}' \
    | awk '/^(cloudmart-|umer131\/cloudmart-)/' \
    | xargs -r docker rmi

echo "===== FINAL VERIFICATION ====="

kubectl get namespaces

docker ps -a

docker system df

echo "======================================"
echo " CLEANUP COMPLETED SUCCESSFULLY"
echo "======================================"

date -u
