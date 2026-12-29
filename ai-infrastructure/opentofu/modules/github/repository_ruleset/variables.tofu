variable "repository" {
  type = string
}
variable "name" {
  type = string
}
variable "target" {
  type    = string
  default = "branch"
}
variable "enforcement" {
  type    = string
  default = "active"
}
variable "included_refs" {
  type = list(string)
}
variable "excluded_refs" {
  type    = list(string)
  default = []
}
variable "bypass_actors" {
  type = list(object({
    actor_id    = number
    actor_type  = string
    bypass_mode = string
  }))
  default = []
}
variable "deletion" {
  type = bool
}
variable "non_fast_forward" {
  type = bool
}
variable "required_linear_history" {
  type = bool
}
variable "required_signatures" {
  type = bool
}
variable "allowed_merge_methods" {
  type = list(string)
}
variable "required_approving_review_count" {
  type    = number
  default = 0
}
variable "required_checks" {
  description = "ID of the GitHub App that reports each check, by check name"
  type        = map(number)
}
