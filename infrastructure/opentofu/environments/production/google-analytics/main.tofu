module "google_analytics_property" {
  source        = "../../../modules/google-analytics/property"
  account_id    = var.google_analytics_account_id
  display_name  = "hongbomiao"
  time_zone     = "America/Los_Angeles"
  currency_code = "USD"
}

module "google_analytics_web_data_stream" {
  source       = "../../../modules/google-analytics/web_data_stream"
  property_id  = module.google_analytics_property.property_id
  display_name = "hongbomiao"
  default_uri  = "https://www.hongbomiao.com"
}

module "google_analytics_data_retention_settings" {
  source                          = "../../../modules/google-analytics/data_retention_settings"
  property_id                     = module.google_analytics_property.property_id
  event_data_retention            = "FOURTEEN_MONTHS"
  reset_user_data_on_new_activity = true
}
