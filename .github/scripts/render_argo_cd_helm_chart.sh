#!/usr/bin/env bash
set -euo pipefail

# Renders the Helm chart of an Argo CD application the way Argo CD does, one file for each environment
application_path=$1
output_path=$2

source=".spec.template.spec.sources[] | select(.chart != null)"
application_set="$application_path/application-set.yaml"
# Applications without a Helm chart, and removed ones, have nothing to render
if ! grep --quiet --no-messages "chart: " "$application_set"; then
  exit 0
fi

repository=$(yq -r "$source | .repoURL" "$application_set")
chart=$(yq -r "$source | .chart" "$application_set")
release=$(yq -r "$source | .helm.releaseName" "$application_set")
namespace=$(yq -r ".spec.template.spec.destination.namespace" "$application_set")

# Argo CD writes OCI registries without a scheme
if [[ $repository == https://* ]]; then
  chart_arguments=("$chart" --repo="$repository")
else
  chart_arguments=("oci://$repository/$chart")
fi

for config in "$application_path"/environments/*/config.yaml; do
  environment=$(yq -r ".environment" "$config")
  version=$(yq -r ".helmChartVersion" "$config")
  name="$(basename "$(dirname "$(dirname "$application_path")")")-$(basename "$application_path")-$environment"
  echo "Rendering $name ($chart $version)"
  helm template "$release" "${chart_arguments[@]}" \
    --version="$version" \
    --namespace="${namespace/'{{.environment}}'/$environment}" \
    --kube-version=1.34.0 \
    --values="$(dirname "$config")/helm-chart/values.yaml" \
    > "$output_path/$name.yaml" || {
    echo "::error file=$config::Failed to render $name ($chart $version)"
    exit 1
  }
done
