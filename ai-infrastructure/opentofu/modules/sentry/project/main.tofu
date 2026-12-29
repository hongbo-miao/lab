terraform {
  required_providers {
    sentry = {
      source = "registry.opentofu.org/jianyuan/sentry"
    }
  }
}

# https://search.opentofu.org/provider/jianyuan/sentry/latest/docs/resources/project
resource "sentry_project" "main" {
  organization  = var.organization
  teams         = var.teams
  name          = var.name
  slug          = var.name
  platform      = var.platform
  resolve_age   = var.resolve_age
  default_rules = false
  client_security = {
    allowed_domains = var.allowed_domains
  }
}
