module "sentry_project_web" {
  source          = "../../../modules/sentry/project"
  organization    = var.sentry_organization
  teams           = ["hongbo-miao"]
  name            = "hongbomiao-com-web-app"
  platform        = "javascript-react"
  resolve_age     = 0
  allowed_domains = ["*"]
}
module "sentry_alert_web_high_priority_issues" {
  source                    = "../../../modules/sentry/alert"
  organization              = var.sentry_organization
  project                   = module.sentry_project_web.internal_id
  name                      = "Send a notification for high priority issues"
  frequency_minutes         = 30
  legacy_trigger_conditions = ["new_high_priority_issue", "existing_high_priority_issue"]
}

module "sentry_project_api_node" {
  source          = "../../../modules/sentry/project"
  organization    = var.sentry_organization
  teams           = ["hongbo-miao"]
  name            = "api-node"
  platform        = "node-fastify"
  resolve_age     = 24
  allowed_domains = ["www.hongbomiao.com"]
}
module "sentry_alert_api_node_high_priority_issues" {
  source                    = "../../../modules/sentry/alert"
  organization              = var.sentry_organization
  project                   = module.sentry_project_api_node.internal_id
  name                      = "Send a notification for high priority issues"
  frequency_minutes         = 30
  legacy_trigger_conditions = ["new_high_priority_issue", "existing_high_priority_issue"]
}

module "sentry_project_api_python" {
  source          = "../../../modules/sentry/project"
  organization    = var.sentry_organization
  teams           = ["hongbo-miao"]
  name            = "api-python"
  platform        = "python-fastapi"
  resolve_age     = 0
  allowed_domains = ["*"]
}
module "sentry_alert_api_python_high_priority_issues" {
  source                    = "../../../modules/sentry/alert"
  organization              = var.sentry_organization
  project                   = module.sentry_project_api_python.internal_id
  name                      = "Send a notification for high priority issues"
  frequency_minutes         = 30
  legacy_trigger_conditions = ["new_high_priority_issue", "existing_high_priority_issue"]
}

module "sentry_project_web_server" {
  source          = "../../../modules/sentry/project"
  organization    = var.sentry_organization
  teams           = ["hongbo-miao"]
  name            = "hongbomiao-com-web-server"
  platform        = "rust-axum"
  resolve_age     = 0
  allowed_domains = ["*"]
}
module "sentry_alert_web_server_high_priority_issues" {
  source                    = "../../../modules/sentry/alert"
  organization              = var.sentry_organization
  project                   = module.sentry_project_web_server.internal_id
  name                      = "Send a notification for high priority issues"
  frequency_minutes         = 30
  legacy_trigger_conditions = ["new_high_priority_issue", "existing_high_priority_issue"]
}
