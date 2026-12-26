terraform {
  required_providers {
    cloudflare = {
      source = "cloudflare/cloudflare"
    }
  }
}

# https://search.opentofu.org/provider/cloudflare/cloudflare/latest/docs/resources/zone
resource "cloudflare_zone" "main" {
  name = var.name
  type = var.type
  account = {
    id = var.account_id
  }

  # Deleting the zone would take the site offline
  lifecycle {
    prevent_destroy = true
  }
}
