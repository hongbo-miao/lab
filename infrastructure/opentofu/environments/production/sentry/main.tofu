module "sentry_project_web" {
  source          = "../../../modules/sentry/project"
  organization    = var.sentry_organization
  teams           = ["hongbo-miao"]
  name            = "hm-web"
  platform        = "javascript-react"
  resolve_age     = 0
  allowed_domains = ["*"]
}
module "sentry_alert_web_high_priority_issues" {
  source                    = "../../../modules/sentry/alert"
  organization              = var.sentry_organization
  project                   = module.sentry_project_web.slug
  name                      = "Send a notification for high priority issues"
  frequency_minutes         = 30
  legacy_trigger_conditions = ["new_high_priority_issue", "existing_high_priority_issue"]
}

module "sentry_project_api_node" {
  source          = "../../../modules/sentry/project"
  organization    = var.sentry_organization
  teams           = ["hongbo-miao"]
  name            = "hm-api-node"
  platform        = "node-express"
  resolve_age     = 24
  allowed_domains = ["www.hongbomiao.com"]
}
module "sentry_alert_api_node_high_priority_issues" {
  source                    = "../../../modules/sentry/alert"
  organization              = var.sentry_organization
  project                   = module.sentry_project_api_node.slug
  name                      = "Send a notification for high priority issues"
  frequency_minutes         = 30
  legacy_trigger_conditions = ["new_high_priority_issue", "existing_high_priority_issue"]
}

module "sentry_project_api_python" {
  source          = "../../../modules/sentry/project"
  organization    = var.sentry_organization
  teams           = ["hongbo-miao"]
  name            = "hm-api-python-fastapi"
  platform        = "python-fastapi"
  resolve_age     = 0
  allowed_domains = ["*"]
}
module "sentry_alert_api_python_high_priority_issues" {
  source                    = "../../../modules/sentry/alert"
  organization              = var.sentry_organization
  project                   = module.sentry_project_api_python.slug
  name                      = "Send a notification for high priority issues"
  frequency_minutes         = 30
  legacy_trigger_conditions = ["new_high_priority_issue", "existing_high_priority_issue"]
}

import {
  to = module.sentry_project_web.sentry_project.main
  id = "hongbomiao/hm-web"
}
import {
  to = module.sentry_alert_web_high_priority_issues.sentry_alert.main
  id = "hongbomiao/1184564"
}

import {
  to = module.sentry_project_api_node.sentry_project.main
  id = "hongbomiao/hm-api-node"
}
import {
  to = module.sentry_alert_api_node_high_priority_issues.sentry_alert.main
  id = "hongbomiao/837954"
}

import {
  to = module.sentry_project_api_python.sentry_project.main
  id = "hongbomiao/hm-api-python-fastapi"
}
import {
  to = module.sentry_alert_api_python_high_priority_issues.sentry_alert.main
  id = "hongbomiao/1184576"
}
