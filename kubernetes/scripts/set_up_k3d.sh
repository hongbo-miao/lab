#!/usr/bin/env bash
set -e

echo "# Setup K3d"
k3d cluster create west --config=k3d/west-cluster-config.yaml
k3d cluster create dev --config=k3d/dev-cluster-config.yaml
# k3d cluster delete west
# k3d cluster delete dev

kubectl config use-context k3d-west
# kubectl config use-context k3d-dev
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
