terraform {
  required_providers {
    posthog = {
      source = "registry.opentofu.org/posthog/posthog"
    }
  }
}

# https://search.opentofu.org/provider/posthog/posthog/latest/docs/resources/project_settings
resource "posthog_project_settings" "main" {
  app_urls                      = var.app_urls
  recording_domains             = var.recording_domains
  session_recording_opt_in      = var.session_recording_opt_in
  heatmaps_opt_in               = var.heatmaps_opt_in
  autocapture_web_vitals_opt_in = var.autocapture_web_vitals_opt_in
  autocapture_exceptions_opt_in = var.autocapture_exceptions_opt_in
  surveys_opt_in                = var.surveys_opt_in
}
