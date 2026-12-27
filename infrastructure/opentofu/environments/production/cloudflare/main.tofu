module "cloudflare_zone" {
  source     = "../../../modules/cloudflare/zone"
  account_id = var.cloudflare_account_id
  name       = var.cloudflare_domain
}

# DNS
# Reserved address that leads nowhere, so Cloudflare can redirect the apex domain to www
module "cloudflare_dns_record_apex" {
  source  = "../../../modules/cloudflare/dns_record"
  zone_id = module.cloudflare_zone.id
  name    = var.cloudflare_domain
  type    = "A"
  content = "192.0.2.1"
  proxied = true
}

module "cloudflare_dns_record_www" {
  source  = "../../../modules/cloudflare/dns_record"
  zone_id = module.cloudflare_zone.id
  name    = "www.${var.cloudflare_domain}"
  type    = "CNAME"
  content = "hongbomiao-com.onrender.com"
  proxied = true
}

module "cloudflare_dns_record_dmarc" {
  source  = "../../../modules/cloudflare/dns_record"
  zone_id = module.cloudflare_zone.id
  name    = "_dmarc.${var.cloudflare_domain}"
  type    = "TXT"
  content = "\"v=DMARC1; p=reject; rua=mailto:9ccc0584efb340fea2b93f69bad0ae4f@dmarc-reports.cloudflare.net\""
}

module "cloudflare_dns_record_spf" {
  source  = "../../../modules/cloudflare/dns_record"
  zone_id = module.cloudflare_zone.id
  name    = var.cloudflare_domain
  type    = "TXT"
  content = "\"v=spf1 -all\""
  comment = "This domain sends no email"
}

module "cloudflare_dns_record_site_verification" {
  source = "../../../modules/cloudflare/dns_record"
  for_each = {
    keybase   = "keybase-site-verification=ujYfj5Z0WpLmSatQ7g1wV9BM2TXIfN-iEzzbLqK_E5o"
    pinterest = "pinterest-site-verification=3dffcc67db8327b54bc5977b41934d82"
  }
  zone_id = module.cloudflare_zone.id
  name    = var.cloudflare_domain
  type    = "TXT"
  content = "\"${each.value}\""
}

module "cloudflare_zone_dnssec" {
  source  = "../../../modules/cloudflare/zone_dnssec"
  zone_id = module.cloudflare_zone.id
}

# Settings that have been set explicitly; the rest keep Cloudflare's defaults
module "cloudflare_zone_setting" {
  source = "../../../modules/cloudflare/zone_setting"
  for_each = {
    always_online      = "on"
    always_use_https   = "on"
    browser_cache_ttl  = 0
    hotlink_protection = "on"
    http3              = "on"
    ipv6               = "on"
    min_tls_version    = "1.2"
    rocket_loader      = "off"
    security_header = {
      strict_transport_security = {
        enabled            = true
        include_subdomains = true
        max_age            = 31536000
        nosniff            = true
        preload            = true
      }
    }
    ssl             = "strict"
    tls_client_auth = "on"
  }
  zone_id    = module.cloudflare_zone.id
  setting_id = each.key
  value      = each.value
}

module "cloudflare_ruleset_redirect" {
  source  = "../../../modules/cloudflare/ruleset"
  zone_id = module.cloudflare_zone.id
  name    = "default"
  phase   = "http_request_dynamic_redirect"
  rules = [
    {
      ref         = "apex_to_www"
      description = "Redirect the apex domain to www"
      # Browsers need plain HTTP to go to HTTPS on the same host first, for HSTS preload
      expression = "(ssl and http.host eq \"${var.cloudflare_domain}\")"
      action     = "redirect"
      action_parameters = {
        from_value = {
          status_code           = 301
          preserve_query_string = true
          target_url = {
            expression = "concat(\"https://www.${var.cloudflare_domain}\", http.request.uri.path)"
          }
        }
      }
    }
  ]
}

module "cloudflare_page_rule_apex_to_www" {
  source  = "../../../modules/cloudflare/page_rule"
  zone_id = module.cloudflare_zone.id
  target  = "https://${var.cloudflare_domain}/*"
  actions = {
    forwarding_url = {
      url         = "https://www.${var.cloudflare_domain}/$1"
      status_code = 301
    }
  }
}

module "cloudflare_tunnel_hm" {
  source     = "../../../modules/cloudflare/zero_trust_tunnel_cloudflared"
  account_id = var.cloudflare_account_id
  name       = "hm-tunnel"
}
