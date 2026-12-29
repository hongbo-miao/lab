variable "stack_id" {
  type = number
}
variable "name" {
  type = string
}
variable "allowed_origins" {
  type = list(string)
}
variable "extra_log_attributes" {
  type    = map(string)
  default = {}
}
variable "settings" {
  type    = map(string)
  default = {}
}
