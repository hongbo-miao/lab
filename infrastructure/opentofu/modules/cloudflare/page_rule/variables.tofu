variable "zone_id" {
  type = string
}
variable "target" {
  type = string
}
variable "priority" {
  type    = number
  default = 1
}
variable "status" {
  type    = string
  default = "active"
}
variable "actions" {
  type = any
}
