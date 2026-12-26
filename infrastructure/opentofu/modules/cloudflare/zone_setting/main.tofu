terraform {
  required_providers {
    cloudflare = {
      source = "cloudflare/cloudflare"
    }
  }
}

# https://search.opentofu.org/provider/cloudflare/cloudflare/latest/docs/resources/zone_setting
resource "cloudflare_zone_setting" "main" {
  zone_id    = var.zone_id
  setting_id = var.setting_id
  value      = var.value
}
