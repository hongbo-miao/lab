#!/usr/bin/env bash
set -e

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
# helm uninstall traefik --namespace=hm-traefik
# kubectl delete namespace hm-traefik
echo "=================================================="


echo "# Install HTTPRoute for the namespace hm-prefect"
kubectl apply --filename=kubernetes/manifests/traefik/hm-prefect-http-route.yaml
# kubectl delete --filename=kubernetes/manifests/traefik/hm-prefect-http-route.yaml
echo "=================================================="
