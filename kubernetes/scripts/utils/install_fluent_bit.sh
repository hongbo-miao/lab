#!/usr/bin/env bash
set -e

echo "# Install Fluent Bit"
# https://docs.fluentbit.io/manual/installation/downloads/kubernetes
helm upgrade \
  fluent-bit \
  fluent-bit-collector \
  --install \
  --repo=https://fluent.github.io/helm-charts \
  --namespace=hm-elastic \
  --values=kubernetes/manifests/fluent-bit/helm/my-values.yaml
# helm uninstall fluent-bit --namespace=hm-elastic
echo "=================================================="
