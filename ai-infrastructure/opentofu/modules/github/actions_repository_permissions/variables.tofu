variable "repository" {
  type = string
}
variable "github_owned_allowed" {
  type = bool
}
variable "verified_allowed" {
  type = bool
}
variable "patterns_allowed" {
  type = set(string)
}
variable "sha_pinning_required" {
  type = bool
}
