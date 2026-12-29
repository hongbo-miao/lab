terraform {
  required_providers {
    sentry = {
      source = "registry.opentofu.org/jianyuan/sentry"
    }
  }
}

# https://search.opentofu.org/provider/jianyuan/sentry/latest/docs/datasources/project_issue_stream_monitor
data "sentry_project_issue_stream_monitor" "main" {
  organization = var.organization
  project      = var.project
}

# https://search.opentofu.org/provider/jianyuan/sentry/latest/docs/resources/alert
resource "sentry_alert" "main" {
  organization              = var.organization
  name                      = var.name
  monitor_ids               = [data.sentry_project_issue_stream_monitor.main.id]
  frequency_minutes         = var.frequency_minutes
  legacy_trigger_conditions = var.legacy_trigger_conditions
  action_filters = [
    {
      logic_type = "all"
      actions = [
        {
          email = {
            target_type      = "issue_owners"
            fallthrough_type = "ActiveMembers"
          }
        }
      ]
    }
  ]
}
