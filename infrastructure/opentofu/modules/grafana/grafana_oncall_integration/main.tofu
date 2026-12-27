terraform {
  required_providers {
    grafana = {
      source = "registry.opentofu.org/grafana/grafana"
    }
  }
}

# https://search.opentofu.org/provider/grafana/grafana/latest/docs/resources/oncall_integration
resource "grafana_oncall_integration" "main" {
  name = var.name
  type = var.type
  default_route {
    escalation_chain_id = var.escalation_chain_id
  }
  lifecycle {
    # A new integration gets a new inbound email address
    prevent_destroy = true
  }
}
