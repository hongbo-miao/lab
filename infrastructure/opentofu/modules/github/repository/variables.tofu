variable "name" {
  type = string
}
variable "description" {
  type = string
}
variable "homepage_url" {
  type = string
}
variable "visibility" {
  type = string
}
variable "topics" {
  type = set(string)
}
variable "has_issues" {
  type = bool
}
variable "has_discussions" {
  type = bool
}
variable "has_projects" {
  type = bool
}
variable "has_wiki" {
  type = bool
}
variable "allow_squash_merge" {
  type = bool
}
variable "allow_merge_commit" {
  type = bool
}
variable "allow_rebase_merge" {
  type = bool
}
variable "allow_auto_merge" {
  type = bool
}
variable "delete_branch_on_merge" {
  type = bool
}
variable "secret_scanning" {
  type = string
}
variable "secret_scanning_push_protection" {
  type = string
}
