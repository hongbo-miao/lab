#!/usr/bin/env bash
set -e

echo "# Install InfluxDB"
# https://github.com/influxdata/helm-charts/tree/master/charts/influxdb3-core
helm upgrade \
  influxdb \
  influxdb3-core \
  --install \
  --repo=https://helm.influxdata.com \
  --namespace=hm-influxdb \
  --create-namespace \
  --values=kubernetes/manifests/influxdb/helm/my-values.yaml
# helm uninstall influxdb --namespace=hm-influxdb
# kubectl delete namespace hm-influxdb

# Create the admin token right after the first install, because whoever asks first gets it
# kubectl exec influxdb-0 --namespace=hm-influxdb -- influxdb3 create token --admin
# kubectl exec influxdb-0 --namespace=hm-influxdb -- influxdb3 create database primary --token=xxx
# http://localhost:20622
echo "=================================================="
