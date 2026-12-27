variable "google_analytics_account_id" {
  type = string
}
variable "google_analytics_property_id" {
  type = string
}
variable "google_analytics_web_data_stream_id" {
  type = string
}
variable "google_credentials" {
  type      = string
  sensitive = true
}
