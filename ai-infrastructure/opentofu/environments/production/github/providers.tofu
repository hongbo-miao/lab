# Without a token, the provider uses the account signed in to the GitHub CLI
provider "github" {
  owner = var.github_owner
}
