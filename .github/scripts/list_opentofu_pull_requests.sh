#!/usr/bin/env bash
set -euo pipefail

# Lists the open pull requests that change an OpenTofu project, the oldest first
project=$1
module=${project%-cloud}

# shellcheck disable=SC2016
gh api graphql --paginate \
  -F owner='{owner}' \
  -F name='{repo}' \
  -f query='
    query($owner: String!, $name: String!, $endCursor: String) {
      repository(owner: $owner, name: $name) {
        pullRequests(states: OPEN, baseRefName: "main", first: 50, after: $endCursor) {
          nodes {
            number
            files(first: 100) {
              nodes {
                path
              }
            }
          }
          pageInfo {
            hasNextPage
            endCursor
          }
        }
      }
    }' |
  jq --raw-output --arg project "$project" --arg module "$module" '
    .data.repository.pullRequests.nodes[]
    | select(any(.files.nodes[]?.path;
        startswith("ai-infrastructure/opentofu/environments/production/\($project)/")
        or startswith("ai-infrastructure/opentofu/modules/\($module)/")))
    | .number' |
  sort --numeric-sort
