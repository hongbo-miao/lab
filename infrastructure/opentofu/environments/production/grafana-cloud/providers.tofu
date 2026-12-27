provider "grafana" {
  url  = var.grafana_cloud_url
  auth = var.grafana_cloud_service_account_token
}
