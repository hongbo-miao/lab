#!/usr/bin/env bash
set -e

echo "# Setup kind"
kind create cluster --name=west --config=kind/west-cluster-config.yaml
# Delete: kind delete cluster --name=west

kubectl config use-context kind-west
echo "=================================================="

echo "# Install Traefik"
kubectl apply \
  --server-side \
  --filename=https://github.com/kubernetes-sigs/gateway-api/releases/download/v1.7.0/standard-install.yaml
helm upgrade \
  traefik \
  traefik \
  --install \
  --repo=https://traefik.github.io/charts \
  --namespace=hm-traefik \
  --create-namespace \
  --set=providers.kubernetesGateway.enabled=true \
  --set=providers.kubernetesIngress.enabled=false \
  --set=ingressClass.enabled=false \
  --set=gateway.listeners.web.namespacePolicy.from=All
echo "=================================================="
