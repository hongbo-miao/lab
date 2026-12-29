terraform {
  required_providers {
    grafana = {
      source = "registry.opentofu.org/grafana/grafana"
    }
  }
}

# https://search.opentofu.org/provider/grafana/grafana/latest/docs/resources/oncall_escalation_chain
resource "grafana_oncall_escalation_chain" "main" {
  name = var.name
}
