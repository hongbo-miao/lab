terraform {
  required_providers {
    github = {
      source = "integrations/github"
    }
  }
}

# https://search.opentofu.org/provider/integrations/github/latest/docs/resources/workflow_repository_permissions
resource "github_workflow_repository_permissions" "main" {
  repository                       = var.repository
  default_workflow_permissions     = var.default_workflow_permissions
  can_approve_pull_request_reviews = var.can_approve_pull_request_reviews
}
