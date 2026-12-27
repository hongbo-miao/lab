variable "grafana_cloud_url" {
  type = string
}
variable "grafana_cloud_username" {
  type = string
}
variable "grafana_cloud_service_account_token" {
  type      = string
  sensitive = true
}
