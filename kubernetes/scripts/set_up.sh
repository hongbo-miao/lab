#!/usr/bin/env bash
set -e

cd "$(git rev-parse --show-toplevel)"

# Optional: focus_opa_debug.sh, install_linkerd_buoyant.sh, install_yugabyte.sh
is_debug=false

export ORG_DOMAIN="k8s-hongbomiao.com"

CLUSTERS=("west")

source kubernetes/scripts/utils/set_up_k3d.sh "${CLUSTERS[@]}"

for cluster in "${CLUSTERS[@]}"; do
  echo "# Install Gateway API on: k3d-${cluster}"
  kubectl apply \
    --context="k3d-${cluster}" \
    --server-side \
    --filename=https://github.com/kubernetes-sigs/gateway-api/releases/download/v1.7.0/standard-install.yaml
  echo "=================================================="
done

if [ $is_debug = false ]; then
  source kubernetes/scripts/utils/install_linkerd.sh "${CLUSTERS[@]}"
fi

for cluster in "${CLUSTERS[@]}"; do
  echo "# Install Traefik on: k3d-${cluster}"
  helm upgrade \
    traefik \
    traefik \
    --install \
    --repo=https://traefik.github.io/charts \
    --kube-context="k3d-${cluster}" \
    --namespace=hm-traefik \
    --create-namespace \
    --set=providers.kubernetesGateway.enabled=true \
    --set=providers.kubernetesIngress.enabled=false \
    --set=ingressClass.enabled=false \
    --set=gateway.listeners.web.namespacePolicy.from=All
  echo "=================================================="
done
if [ $is_debug = false ]; then
  source kubernetes/scripts/utils/patch_ingress.sh "${CLUSTERS[@]}"
fi
sleep 30

echo "# West cluster"
kubectl config use-context k3d-west
echo "=================================================="

if [ $is_debug = false ]; then
  source kubernetes/scripts/utils/install_linkerd_viz.sh
fi

source kubernetes/scripts/utils/install_elastic.sh
if [ $is_debug = false ]; then
  source kubernetes/scripts/utils/install_fluent_bit.sh
fi
source kubernetes/scripts/utils/install_dgraph.sh
source kubernetes/scripts/utils/install_postgres.sh
if [ $is_debug = false ]; then
  source kubernetes/scripts/utils/install_hm_kafka.sh
  source kubernetes/scripts/utils/install_hm_kafka_opa_kafka_connect.sh
fi
source kubernetes/scripts/utils/install_west_cluster_apps.sh
source kubernetes/scripts/utils/secure_opal_server.sh
source kubernetes/scripts/utils/secure_config_loader.sh
