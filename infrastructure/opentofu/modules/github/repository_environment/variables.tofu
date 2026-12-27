variable "repository" {
  type = string
}
variable "name" {
  type = string
}
variable "can_admins_bypass" {
  type    = bool
  default = true
}
variable "deployment_branches" {
  description = "Branches that may use the environment; empty allows every branch"
  type        = set(string)
  default     = []
}
