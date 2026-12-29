terraform {
  required_providers {
    github = {
      source = "integrations/github"
    }
  }
}

# https://search.opentofu.org/provider/integrations/github/latest/docs/resources/repository_environment
resource "github_repository_environment" "main" {
  repository        = var.repository
  environment       = var.name
  can_admins_bypass = var.can_admins_bypass
  dynamic "deployment_branch_policy" {
    for_each = length(var.deployment_branches) > 0 ? [true] : []
    content {
      protected_branches     = false
      custom_branch_policies = true
    }
  }
}

# https://search.opentofu.org/provider/integrations/github/latest/docs/resources/repository_environment_deployment_policy
resource "github_repository_environment_deployment_policy" "main" {
  for_each       = var.deployment_branches
  repository     = var.repository
  environment    = github_repository_environment.main.environment
  branch_pattern = each.value
}
