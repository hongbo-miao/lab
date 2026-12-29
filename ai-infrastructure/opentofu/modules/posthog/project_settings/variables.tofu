variable "app_urls" {
  type = list(string)
}
variable "recording_domains" {
  type = list(string)
}
variable "session_recording_opt_in" {
  type = bool
}
variable "heatmaps_opt_in" {
  type = bool
}
variable "autocapture_web_vitals_opt_in" {
  type = bool
}
variable "autocapture_exceptions_opt_in" {
  type = bool
}
variable "surveys_opt_in" {
  type = bool
}
