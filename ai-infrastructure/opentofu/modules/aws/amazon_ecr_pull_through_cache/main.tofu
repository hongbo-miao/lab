terraform {
  required_providers {
    aws = {
      source = "registry.opentofu.org/hashicorp/aws"
    }
  }
}

# https://search.opentofu.org/provider/hashicorp/aws/latest/docs/resources/ecr_pull_through_cache_rule
resource "aws_ecr_pull_through_cache_rule" "main" {
  ecr_repository_prefix = var.ecr_repository_prefix
  upstream_registry_url = var.upstream_registry_url
  credential_arn        = var.credential_arn
}
# https://search.opentofu.org/provider/hashicorp/aws/latest/docs/resources/ecr_repository
resource "aws_ecr_repository" "main" {
  for_each = toset(var.upstream_repository_names)
  name     = "${aws_ecr_pull_through_cache_rule.main.ecr_repository_prefix}/${each.value}"
  tags = merge(var.common_tags, {
    "hm_resource_name" = "${var.ecr_repository_prefix}/${each.value}"
  })
}
