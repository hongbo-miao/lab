terraform {
  required_providers {
    grafana = {
      source = "registry.opentofu.org/grafana/grafana"
    }
  }
}

# https://search.opentofu.org/provider/grafana/grafana/latest/docs/resources/oncall_escalation
resource "grafana_oncall_escalation" "main" {
  escalation_chain_id = var.escalation_chain_id
  position            = var.position
  type                = var.type
  persons_to_notify   = var.persons_to_notify
}
