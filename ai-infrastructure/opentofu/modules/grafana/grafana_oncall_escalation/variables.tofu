variable "escalation_chain_id" {
  type = string
}
variable "position" {
  type = number
}
variable "type" {
  type = string
}
variable "persons_to_notify" {
  type    = set(string)
  default = null
}
