#!/usr/bin/env bash
set -e

echo "# Install Yugabyte Operator"
# https://github.com/yugabyte/yugabyte-k8s-operator
YUGABYTE_OPERATOR_DIR="$(mktemp --directory)"
git clone --depth=1 --branch=v0.1.7 https://github.com/yugabyte/yugabyte-k8s-operator.git "${YUGABYTE_OPERATOR_DIR}"
kubectl apply --server-side --filename="${YUGABYTE_OPERATOR_DIR}/crd/concatenated_crd.yaml"
helm upgrade \
  yugabyte-k8s-operator \
  "${YUGABYTE_OPERATOR_DIR}/chart" \
  --install \
  --namespace=hm-yugabyte \
  --create-namespace \
  --values=kubernetes/manifests/yugabyte/helm/my-values.yaml
rm -r -f "${YUGABYTE_OPERATOR_DIR}"
# kubectl delete ybuniverse yugabyte --namespace=hm-yugabyte
# helm uninstall yugabyte-k8s-operator --namespace=hm-yugabyte
# kubectl delete namespace hm-yugabyte
echo "=================================================="

echo "# Install Yugabyte"
kubectl wait releases.operator.yugabyte.io/2.25.2.0-b359 --namespace=hm-yugabyte --for=jsonpath='{.status.success}'=true --timeout=10m
kubectl label nodes --selector='!topology.kubernetes.io/zone' topology.kubernetes.io/region=local topology.kubernetes.io/zone=local
kubectl apply --filename=kubernetes/manifests/yugabyte/yugabyte-universe.yaml
kubectl wait ybuniverse/yugabyte --namespace=hm-yugabyte --for=jsonpath='{.status.universeState}'=Ready --timeout=20m
echo "=================================================="

echo "# Create opa_db in Yugabyte"
YSQL_SERVICE="$(kubectl get service --namespace=hm-yugabyte --selector=app.kubernetes.io/name=yb-tserver --output=name)"
kubectl port-forward "${YSQL_SERVICE}" --namespace=hm-yugabyte 5433:5433 &
sleep 5
psql postgresql://yugabyte@localhost:5433/yugabyte --command="create role admin with login password 'passw0rd';"
psql postgresql://yugabyte@localhost:5433/yugabyte --command="create database opa_db owner admin;"
echo "=================================================="

echo "# Initialize OPA Data in Yugabyte"
YUGABYTEDB_URL="yugabytedb://admin:passw0rd@localhost:5433/opa_db?sslmode=disable&search_path=public"
migrate -database "${YUGABYTEDB_URL}" -path kubernetes/data/postgres/opa_db/migrations up
pgrep kubectl | xargs kill -9
echo "=================================================="
