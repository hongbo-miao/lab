terraform {
  required_providers {
    grafana = {
      source = "registry.opentofu.org/grafana/grafana"
    }
  }
}

# https://search.opentofu.org/provider/grafana/grafana/latest/docs/resources/folder
# https://search.opentofu.org/provider/grafana/grafana/latest/docs/resources/frontend_o11y_app
resource "grafana_frontend_o11y_app" "main" {
  stack_id             = var.stack_id
  name                 = var.name
  allowed_origins      = var.allowed_origins
  extra_log_attributes = var.extra_log_attributes
  settings             = var.settings
}
