module "posthog_project_settings" {
  source                        = "../../../modules/posthog/project_settings"
  app_urls                      = ["https://www.hongbomiao.com"]
  recording_domains             = ["https://www.hongbomiao.com"]
  session_recording_opt_in      = true
  heatmaps_opt_in               = true
  autocapture_web_vitals_opt_in = true
  # Sentry tracks errors
  autocapture_exceptions_opt_in = false
  surveys_opt_in                = false
}
