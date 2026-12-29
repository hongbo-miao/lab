terraform {
  required_providers {
    github = {
      source = "integrations/github"
    }
  }
}

# https://search.opentofu.org/provider/integrations/github/latest/docs/resources/issue_label
resource "github_issue_label" "main" {
  repository  = var.repository
  name        = var.name
  color       = var.color
  description = var.description
  lifecycle {
    # Deleting a label also removes it from every issue and pull request
    prevent_destroy = true
  }
}
