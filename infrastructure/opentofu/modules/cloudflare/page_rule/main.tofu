terraform {
  required_providers {
    cloudflare = {
      source = "cloudflare/cloudflare"
    }
  }
}

# https://search.opentofu.org/provider/cloudflare/cloudflare/latest/docs/resources/page_rule
resource "cloudflare_page_rule" "main" {
  zone_id  = var.zone_id
  target   = var.target
  priority = var.priority
  status   = var.status
  actions  = var.actions
}
