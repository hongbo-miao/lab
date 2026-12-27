terraform {
  required_providers {
    googlemarketing = {
      source = "registry.opentofu.org/rockingsoft/googlemarketing"
    }
  }
}

# https://github.com/rockingsoft/terraform-provider-googlemarketing/blob/main/docs/resources/ga4_data_retention_settings.md
resource "googlemarketing_ga4_data_retention_settings" "main" {
  parent_id                       = var.property_id
  event_data_retention            = var.event_data_retention
  reset_user_data_on_new_activity = var.reset_user_data_on_new_activity
}
