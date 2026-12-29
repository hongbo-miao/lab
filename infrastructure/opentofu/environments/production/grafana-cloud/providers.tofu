provider "grafana" {
  url                            = var.grafana_cloud_url
  auth                           = var.grafana_cloud_service_account_token
  cloud_access_policy_token      = var.grafana_cloud_access_policy_token
  frontend_o11y_api_access_token = var.grafana_cloud_access_policy_token
}
