variable "cloudflare_account_id" {
  type = string
}
variable "cloudflare_domain" {
  type = string
}
# Kept out of the repository because Cloudflare's proxy hides these addresses
variable "cloudflare_apex_ipv4_addresses" {
  type = map(string)
}
