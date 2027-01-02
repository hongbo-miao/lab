module "github_repository_lab" {
  source      = "../../../modules/github/repository"
  name        = "lab"
  description = "research & development"
  visibility  = "public"
  topics = [
    "aerospace",
    "ai-agents",
    "autonomous-driving",
    "cfd",
    "cloud-native",
    "computer-vision",
    "embedded",
    "graphql",
    "hpc",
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
    "transformers",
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
  }
}

module "github_actions_repository_permissions" {
  source               = "../../../modules/github/actions_repository_permissions"
  repository           = module.github_repository_lab.name
  sha_pinning_required = true
  github_owned_allowed = true
  verified_allowed     = true
  patterns_allowed = [
    "actions-rust-lang/setup-rust-toolchain@*",
    "amannn/action-semantic-pull-request@*",
    "arduino/setup-protoc@*",
    "awalsh128/cache-apt-pkgs-action@*",
    "bazel-contrib/setup-bazel@*",
    "bmuschko/setup-kubeconform@*",
    "dataaxiom/ghcr-cleanup-action@*",
    "dawidd6/action-download-artifact@*",
    "dorny/paths-filter@*",
    "golangci/golangci-lint-action@*",
    "jbergstroem/hadolint-gh-action@*",
    "jidicula/clang-format-action@*",
    "jurplel/install-qt-action@*",
    "jurplel/install-qt-action/action@*",
    "kentaro-m/auto-assign-action@*",
    "leanprover/lean-action@*",
    "maxim-lobanov/setup-xcode@*",
    "open-policy-agent/setup-opa@*",
    "opentofu/setup-opentofu@*",
    "pnpm/setup@*",
    "prefix-dev/setup-pixi@*",
    "reactivecircus/android-emulator-runner@*",
    "ros-tooling/action-ros-ci@*",
    "ros-tooling/setup-ros@*",
    "sbt/setup-sbt@*",
    "schneegans/dynamic-badges-action@*",
    "swatinem/rust-cache@*",
    "wagoid/commitlint-github-action@*",
  ]
}

# Workflows that need to write declare it themselves
module "github_workflow_repository_permissions" {
  source                           = "../../../modules/github/workflow_repository_permissions"
  repository                       = module.github_repository_lab.name
  default_workflow_permissions     = "read"
  can_approve_pull_request_reviews = false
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

# Published Docker images and releases run only from main
module "github_repository_environment_docker_publish" {
  source              = "../../../modules/github/repository_environment"
  repository          = module.github_repository_lab.name
  name                = "docker-publish"
  can_admins_bypass   = false
  deployment_branches = ["main"]
}

module "github_repository_environment_release" {
  source              = "../../../modules/github/repository_environment"
  repository          = module.github_repository_lab.name
  name                = "release"
  can_admins_bypass   = false
  deployment_branches = ["main"]
}

# Badge, deploy and Docker prune run only from main
module "github_repository_environment_maintenance" {
  source              = "../../../modules/github/repository_environment"
  repository          = module.github_repository_lab.name
  name                = "maintenance"
  can_admins_bypass   = false
  deployment_branches = ["main"]
}

# Labels that bots create, such as released and size:S, stay out because the bots manage them
module "github_issue_label" {
  source = "../../../modules/github/issue_label"
  for_each = {
    "bug"             = "d73a4a"
    "duplicate"       = "cfd3d7"
    "enhancement"     = "a2eeef"
    "feature request" = "89ef45"
    "need triage"     = "5319e7"
    "performance"     = "b3bef2"
    "security"        = "49e3ff"
    "stale"           = "ffffff"
  }
  repository = module.github_repository_lab.name
  name       = each.key
  color      = each.value
}
