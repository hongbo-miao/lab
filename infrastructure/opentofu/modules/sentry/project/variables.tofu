variable "organization" {
  type = string
}
variable "teams" {
  type = list(string)
}
variable "name" {
  type = string
}
variable "platform" {
  type = string
}
variable "resolve_age" {
  type        = number
  description = "Hours without new events before an issue resolves itself, 0 means never"
}
variable "allowed_domains" {
  type = list(string)
}
