terraform {
  backend "s3" {
    bucket  = "production-hm-opentofu-state"
    key     = "google-analytics/terraform.tfstate"
    region  = "auto"
    profile = "cloudflare-r2"
    endpoints = {
      "s3" = "https://de4af66874ab531bd70d853ea54341ce.r2.cloudflarestorage.com"
    }
    use_lockfile = true
    # Skip AWS-specific validations as Cloudflare R2 provides different settings
    skip_credentials_validation = true
    skip_region_validation      = true
    skip_requesting_account_id  = true
    skip_s3_checksum            = true
  }
  required_providers {
    # https://github.com/rockingsoft/terraform-provider-googlemarketing
    googlemarketing = {
      source  = "rockingsoft/googlemarketing"
      version = "2.0.1"
    }
  }
  required_version = ">= 1.11"
}
