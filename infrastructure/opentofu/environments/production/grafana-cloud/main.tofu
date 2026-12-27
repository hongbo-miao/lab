# IRM
data "grafana_oncall_user" "hongbo_miao" {
  username = var.grafana_cloud_username
}

# IRM - Escalation Chain - ticket
module "grafana_oncall_escalation_chain_ticket" {
  source = "../../../modules/grafana/grafana_oncall_escalation_chain"
  name   = "ticket"
}
module "grafana_oncall_escalation_ticket_notify" {
  source              = "../../../modules/grafana/grafana_oncall_escalation"
  escalation_chain_id = module.grafana_oncall_escalation_chain_ticket.id
  position            = 0
  type                = "notify_persons"
  persons_to_notify   = [data.grafana_oncall_user.hongbo_miao.id]
}

# IRM - Integration - ticket-email
# Emails with the same subject share an alert group, and one whose body is "OK" resolves it
module "grafana_oncall_integration_ticket_email" {
  source              = "../../../modules/grafana/grafana_oncall_integration"
  name                = "ticket-email"
  type                = "inbound_email"
  escalation_chain_id = module.grafana_oncall_escalation_chain_ticket.id
}
