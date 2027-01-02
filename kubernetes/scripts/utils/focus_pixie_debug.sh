#!/usr/bin/env bash
set -e

echo "# Remove OPA"
perl -p0i -e 's/# ---- OPA BEGIN ----.*?# ---- OPA END ----//sg' manifests/west/graphql-server-deployment.yaml
echo "=================================================="

echo "# Install the app"
kubectl apply --filename=kubernetes/manifests/west/hm-namespace.yaml
kubectl apply --filename=kubernetes/manifests/west --selector=app.kubernetes.io/name=graphql-server
kubectl apply --filename=kubernetes/manifests/west --selector=app.kubernetes.io/name=grpc-server
echo "=================================================="
