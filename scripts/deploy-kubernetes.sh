#!/usr/bin/env bash

set -euo pipefail

NAMESPACE="devops-lab"
REGISTRY="umer131"
VERSION="${1:?Usage: deploy-kubernetes.sh IMAGE_VERSION}"

cd "$(dirname "$0")/.."

if [[ ! "$VERSION" =~ ^v[0-9]+\.[0-9]+\.[0-9]+$ ]]; then
    echo "ERROR: Invalid image version: $VERSION"
    exit 1
fi

echo "===== KUBERNETES DEPLOYMENT ====="
echo "Namespace: $NAMESPACE"
echo "Image version: $VERSION"

echo "===== CLUSTER CONNECTIVITY ====="

kubectl get nodes
kubectl get namespace "$NAMESPACE"

echo "===== DATABASE PREREQUISITES ====="

kubectl get secret cloudmart-db-secret -n "$NAMESPACE"
kubectl get pvc postgres-pvc -n "$NAMESPACE"

kubectl rollout status deployment/postgres \
    -n "$NAMESPACE" --timeout=180s

echo "===== VERIFY PUBLISHED IMAGES ====="

for SERVICE in frontend product order
do
    IMAGE="$REGISTRY/cloudmart-$SERVICE:$VERSION"

    docker manifest inspect "$IMAGE" >/dev/null

    echo "Verified: $IMAGE"
done

echo "===== APPLY APPLICATION CONFIGURATION ====="

kubectl apply -f kubernetes/configmap.yaml

echo "===== DEPLOY MICROSERVICES ====="

for SERVICE in product order frontend
do
    IMAGE="$REGISTRY/cloudmart-$SERVICE:$VERSION"

    echo "Deploying $SERVICE using $IMAGE"

    sed -E \
        "s|image: ${REGISTRY}/cloudmart-${SERVICE}:[^[:space:]]+|image: ${IMAGE}|" \
        "kubernetes/$SERVICE.yaml" \
        | kubectl apply -f -

    kubectl rollout status "deployment/$SERVICE" \
        -n "$NAMESPACE" --timeout=300s

    echo "$SERVICE deployment successful."
done

echo "===== VERIFY DEPLOYED VERSIONS ====="

for SERVICE in frontend product order
do
    EXPECTED="$REGISTRY/cloudmart-$SERVICE:$VERSION"

    ACTUAL=$(kubectl get deployment "$SERVICE" \
        -n "$NAMESPACE" \
        -o jsonpath='{.spec.template.spec.containers[0].image}')

    if [[ "$ACTUAL" != "$EXPECTED" ]]; then
        echo "ERROR: Image version mismatch for $SERVICE"
        exit 1
    fi

    echo "VERIFIED: $ACTUAL"
done

echo "===== FINAL DEPLOYMENT STATUS ====="

kubectl get deployments -n "$NAMESPACE"
kubectl get pods -n "$NAMESPACE" -o wide
kubectl get services -n "$NAMESPACE"
kubectl get pvc -n "$NAMESPACE"

echo "Kubernetes deployment completed successfully."
