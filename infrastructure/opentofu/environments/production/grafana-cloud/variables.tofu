variable "grafana_cloud_url" {
  type = string
}
variable "grafana_cloud_username" {
  type = string
}
variable "grafana_cloud_stack_id" {
  type = number
}
variable "grafana_cloud_service_account_token" {
  type      = string
  sensitive = true
}
variable "grafana_cloud_access_policy_token" {
  type      = string
  sensitive = true
}
variable "grafana_dashboard_uid_prefix" {
  type = string
}
variable "managed_tag" {
  type = string
}
