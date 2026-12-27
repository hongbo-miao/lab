variable "zone_id" {
  type = string
}
variable "name" {
  type = string
}
variable "kind" {
  type    = string
  default = "zone"
}
variable "phase" {
  type = string
}
variable "rules" {
  type = any
}
