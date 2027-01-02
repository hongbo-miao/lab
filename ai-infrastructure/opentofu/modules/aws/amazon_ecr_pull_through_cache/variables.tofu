variable "common_tags" {
  type = map(string)
}
variable "credential_arn" {
  type = string
}
variable "ecr_repository_prefix" {
  type = string
}
variable "upstream_registry_url" {
  type = string
}
variable "upstream_repository_names" {
  type = list(string)
}
