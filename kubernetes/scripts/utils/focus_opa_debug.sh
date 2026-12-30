#!/usr/bin/env bash
set -e

echo "# Turn on debug mode"
perl -p0i -e 's/is_debug=false/is_debug=true/s' kubernetes/scripts/set_up.sh
echo "=================================================="

echo "# Update opal-server replicas from 3 to 1"
perl -p0i -e 's/replicas: 3/replicas: 1/s' kubernetes/manifests/west/opal-server-deployment.yaml
echo "=================================================="

echo "# Remove services"
rm -f kubernetes/manifests/west/grpc-server-configmap.yaml
rm -f kubernetes/manifests/west/grpc-server-deployment.yaml
rm -f kubernetes/manifests/west/grpc-server-service.yaml
echo "=================================================="
