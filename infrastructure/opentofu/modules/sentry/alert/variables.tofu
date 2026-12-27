variable "organization" {
  type = string
}
variable "project" {
  type = string
}
variable "name" {
  type = string
}
variable "frequency_minutes" {
  type = number
}
variable "legacy_trigger_conditions" {
  type = list(string)
}
