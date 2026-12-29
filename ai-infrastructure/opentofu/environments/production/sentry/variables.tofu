variable "sentry_organization" {
  type = string
}
variable "sentry_auth_token" {
  type      = string
  sensitive = true
}
