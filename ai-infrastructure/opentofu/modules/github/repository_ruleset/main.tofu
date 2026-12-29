terraform {
  required_providers {
    github = {
      source = "integrations/github"
    }
  }
}

# https://search.opentofu.org/provider/integrations/github/latest/docs/resources/repository_ruleset
resource "github_repository_ruleset" "main" {
  repository  = var.repository
  name        = var.name
  target      = var.target
  enforcement = var.enforcement
  conditions {
    ref_name {
      include = var.included_refs
      exclude = var.excluded_refs
    }
  }
  dynamic "bypass_actors" {
    for_each = var.bypass_actors
    content {
      actor_id    = bypass_actors.value.actor_id
      actor_type  = bypass_actors.value.actor_type
      bypass_mode = bypass_actors.value.bypass_mode
    }
  }
  rules {
    deletion                = var.deletion
    non_fast_forward        = var.non_fast_forward
    required_linear_history = var.required_linear_history
    required_signatures     = var.required_signatures
    pull_request {
      allowed_merge_methods           = var.allowed_merge_methods
      required_approving_review_count = var.required_approving_review_count
    }
    required_status_checks {
      dynamic "required_check" {
        for_each = var.required_checks
        content {
          context        = required_check.key
          integration_id = required_check.value
        }
      }
    }
  }
}
