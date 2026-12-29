# IRM
data "grafana_oncall_user" "hongbo_miao" {
  username = var.grafana_cloud_username
}

# IRM - Escalation Chain - ticket
module "grafana_oncall_escalation_chain_ticket" {
  source = "../../../modules/grafana/grafana_oncall_escalation_chain"
  name   = "ticket"
}
module "grafana_oncall_escalation_ticket_notify" {
  source              = "../../../modules/grafana/grafana_oncall_escalation"
  escalation_chain_id = module.grafana_oncall_escalation_chain_ticket.id
  position            = 0
  type                = "notify_persons"
  persons_to_notify   = [data.grafana_oncall_user.hongbo_miao.id]
}

# IRM - Integration - ticket-email
# Emails with the same subject share an alert group, and one whose body is "OK" resolves it
module "grafana_oncall_integration_ticket_email" {
  source              = "../../../modules/grafana/grafana_oncall_integration"
  name                = "ticket-email"
  type                = "inbound_email"
  escalation_chain_id = module.grafana_oncall_escalation_chain_ticket.id
}

# Dashboard
# Dashboard - hongbomiao.com
module "grafana_folder_website" {
  source = "../../../modules/grafana/grafana_folder"
  title  = "hongbomiao.com"
}
module "grafana_dashboard_web_server" {
  source      = "../../../modules/grafana/grafana_dashboard"
  folder_uid  = module.grafana_folder_website.uid
  config_json = file("${path.module}/files/web-server/web-server-dashboard.json")
  uid_prefix  = var.grafana_dashboard_uid_prefix
  tags        = [var.managed_tag]
}

# Frontend Observability
# Frontend Observability - hongbomiao.com
module "grafana_frontend_o11y_app_web_app" {
  source          = "../../../modules/grafana/grafana_frontend_o11y_app"
  stack_id        = var.grafana_cloud_stack_id
  name            = "hongbomiao-com-web-app"
  allowed_origins = ["https://hongbomiao.com", "https://www.hongbomiao.com"]
  settings = {
    "combineLabData"      = "0"
    "geolocation.enabled" = "0"
  }
}
output "web_app_faro_collector_endpoint" {
  value = module.grafana_frontend_o11y_app_web_app.collector_endpoint
}
