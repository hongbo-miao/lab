#!/usr/bin/env bash
set -e

echo "# Install Yugabyte"
# https://docs.yugabyte.com/stable/deploy/kubernetes/single-zone/oss/helm-chart
helm upgrade \
  yugabyte \
  yugabyte \
  --install \
  --repo=https://charts.yugabyte.com \
  --namespace=hm-yugabyte \
  --create-namespace \
  --values=kubernetes/manifests/yugabyte/helm/my-values.yaml
# helm uninstall yugabyte --namespace=hm-yugabyte
# kubectl delete namespace hm-yugabyte
echo "=================================================="

echo "# Check Yugabyte"
kubectl rollout status statefulset/yb-master --namespace=hm-yugabyte
kubectl rollout status statefulset/yb-tserver --namespace=hm-yugabyte
echo "=================================================="

echo "# Create opa_db in Yugabyte"
kubectl port-forward service/yb-tservers --namespace=hm-yugabyte 5433:5433 &
sleep 5
psql postgresql://yugabyte@localhost:5433/yugabyte --command="create role admin with login password 'passw0rd';"
psql postgresql://yugabyte@localhost:5433/yugabyte --command="create database opa_db owner admin;"
echo "=================================================="

echo "# Initialize OPA Data in Yugabyte"
POSTGRESQL_URL="postgresql://admin:passw0rd@localhost:5433/opa_db?sslmode=disable&search_path=public"
migrate -database "${POSTGRESQL_URL}" -path kubernetes/data/postgres/opa_db/migrations up
pgrep kubectl | xargs kill -9
echo "=================================================="
