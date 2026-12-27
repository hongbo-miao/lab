terraform {
  required_providers {
    cloudflare = {
      source = "cloudflare/cloudflare"
    }
  }
}

# https://search.opentofu.org/provider/cloudflare/cloudflare/latest/docs/resources/zone_dnssec
resource "cloudflare_zone_dnssec" "main" {
  zone_id = var.zone_id
  status  = var.status
}
