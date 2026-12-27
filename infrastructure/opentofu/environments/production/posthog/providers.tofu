provider "posthog" {
  host       = var.posthog_host
  project_id = var.posthog_project_id
  api_key    = var.posthog_service_account_api_key
}
