terraform {
  required_providers {
    github = {
      source = "integrations/github"
    }
  }
}

# https://search.opentofu.org/provider/integrations/github/latest/docs/resources/actions_repository_permissions
resource "github_actions_repository_permissions" "main" {
  repository      = var.repository
  allowed_actions = "selected"
  allowed_actions_config {
    github_owned_allowed = var.github_owned_allowed
    verified_allowed     = var.verified_allowed
    patterns_allowed     = var.patterns_allowed
  }
}
