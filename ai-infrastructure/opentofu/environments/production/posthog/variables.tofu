variable "posthog_host" {
  type = string
}
variable "posthog_project_id" {
  type = string
}
variable "posthog_api_key" {
  type      = string
  sensitive = true
}
