module "github_repository_lab" {
  source       = "../../../modules/github/repository"
  name         = "lab"
  description  = "research & development"
  homepage_url = "https://www.hongbomiao.com"
  visibility   = "public"
  topics = [
    "aerospace",
    "ai-agents",
    "autonomy",
    "cloud-native",
    "computational-fluid-dynamics",
    "computer-vision",
    "embedded",
    "graphql",
    "high-performance-computing",
    "infrastructure-as-code",
    "kubernetes",
    "llm",
    "machine-learning",
    "matlab",
    "mlops",
    "neural-network",
    "reinforcement-learning",
    "robotics",
    "rust",
    "transformer",
  ]
  has_issues                      = true
  has_discussions                 = true
  has_projects                    = false
  has_wiki                        = false
  allow_squash_merge              = true
  allow_merge_commit              = false
  allow_rebase_merge              = false
  allow_auto_merge                = true
  delete_branch_on_merge          = true
  secret_scanning                 = "enabled"
  secret_scanning_push_protection = "enabled"
}

# The provider does not support require_extra_approval_for_unattributed_changes, which is enabled on GitHub
module "github_repository_ruleset_main" {
  source        = "../../../modules/github/repository_ruleset"
  repository    = module.github_repository_lab.name
  name          = "main"
  included_refs = ["refs/heads/main"]
  bypass_actors = [
    {
      # Repository admin, who can force a merge but not push to main
      actor_id    = 5
      actor_type  = "RepositoryRole"
      bypass_mode = "pull_request"
    }
  ]
  deletion                = true
  non_fast_forward        = true
  required_linear_history = true
  required_signatures     = true
  allowed_merge_methods   = ["squash"]
  required_checks = {
    # GitHub Actions
    "Pull Request Title" = 15368
    "Result"             = 15368
    # OpenTaco
    "digger/plan" = 1143500
  }
}

module "github_actions_repository_permissions" {
  source               = "../../../modules/github/actions_repository_permissions"
  repository           = module.github_repository_lab.name
  github_owned_allowed = true
  verified_allowed     = true
  patterns_allowed = [
    "actions-rust-lang/setup-rust-toolchain@*",
    "amannn/action-semantic-pull-request@*",
    "arduino/setup-protoc@*",
    "awalsh128/cache-apt-pkgs-action@*",
    "bazel-contrib/setup-bazel@*",
    "diggerhq/digger@*",
    "dorny/paths-filter@*",
    "golangci/golangci-lint-action@*",
    "irgaly/setup-mint@*",
    "jbergstroem/hadolint-gh-action@*",
    "jidicula/clang-format-action@*",
    "jurplel/install-qt-action@*",
    "jurplel/install-qt-action/action@*",
    "kentaro-m/auto-assign-action@*",
    "leanprover/lean-action@*",
    "maxim-lobanov/setup-xcode@*",
    "open-policy-agent/setup-opa@*",
    "opentofu/setup-opentofu@*",
    "reactivecircus/android-emulator-runner@*",
    "ros-tooling/action-ros-ci@*",
    "ros-tooling/setup-ros@*",
    "sbt/setup-sbt@*",
    "schneegans/dynamic-badges-action@*",
    "swatinem/rust-cache@*",
    "vlaurin/action-ghcr-prune@*",
    "wagoid/commitlint-github-action@*",
  ]
}

# Pull requests plan with read-only secrets
module "github_repository_environment_opentofu_plan" {
  source     = "../../../modules/github/repository_environment"
  repository = module.github_repository_lab.name
  name       = "opentofu-plan"
}

# Holds the secrets that can change live settings, so only main may use it
module "github_repository_environment_opentofu_apply" {
  source              = "../../../modules/github/repository_environment"
  repository          = module.github_repository_lab.name
  name                = "opentofu-apply"
  can_admins_bypass   = false
  deployment_branches = ["main"]
}

import {
  to = module.github_repository_environment_production.github_repository_environment.main
  id = "${module.github_repository_lab.name}:production"
}

# Releases, deployments and published Docker images run only from main
module "github_repository_environment_production" {
  source              = "../../../modules/github/repository_environment"
  repository          = module.github_repository_lab.name
  name                = "production"
  can_admins_bypass   = false
  deployment_branches = ["main"]
}
