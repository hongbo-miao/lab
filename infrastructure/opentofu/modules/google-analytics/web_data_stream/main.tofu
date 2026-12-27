terraform {
  required_providers {
    googlemarketing = {
      source = "registry.opentofu.org/rockingsoft/googlemarketing"
    }
  }
}

# https://github.com/rockingsoft/terraform-provider-googlemarketing/blob/main/docs/resources/ga4_web_data_stream.md
resource "googlemarketing_ga4_web_data_stream" "main" {
  parent_id    = var.property_id
  display_name = var.display_name
  default_uri  = var.default_uri

  lifecycle {
    prevent_destroy = true
  }
}
