terraform {
  required_providers {
    googlemarketing = {
      source = "registry.opentofu.org/rockingsoft/googlemarketing"
    }
  }
}

# https://github.com/rockingsoft/terraform-provider-googlemarketing/blob/main/docs/resources/ga4_property.md
resource "googlemarketing_ga4_property" "main" {
  parent_id     = var.account_id
  display_name  = var.display_name
  time_zone     = var.time_zone
  currency_code = var.currency_code

  lifecycle {
    prevent_destroy = true
  }
}
