terraform {
  required_providers {
    cloudflare = {
      source = "cloudflare/cloudflare"
    }
  }
}

# https://search.opentofu.org/provider/cloudflare/cloudflare/latest/docs/resources/ruleset
resource "cloudflare_ruleset" "main" {
  zone_id = var.zone_id
  name    = var.name
  kind    = var.kind
  phase   = var.phase
  rules   = var.rules
}
