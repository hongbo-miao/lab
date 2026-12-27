import {
  to = module.google_analytics_property.googlemarketing_ga4_property.main
  id = "${var.google_analytics_account_id}.${var.google_analytics_property_id}"
}
import {
  to = module.google_analytics_web_data_stream.googlemarketing_ga4_web_data_stream.main
  id = "${var.google_analytics_property_id}.${var.google_analytics_web_data_stream_id}"
}
import {
  to = module.google_analytics_data_retention_settings.googlemarketing_ga4_data_retention_settings.main
  id = var.google_analytics_property_id
}
