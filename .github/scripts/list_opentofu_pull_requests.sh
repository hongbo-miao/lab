#!/usr/bin/env bash
set -e -u -o pipefail

# Lists the open pull requests that change an OpenTofu project, the oldest first
project=$1
module=${project%-cloud}

# GraphQL returns at most 100 files, so larger pull requests need a REST call
# shellcheck disable=SC2016
gh api graphql --paginate \
  --field=owner='{owner}' \
  --field=name='{repo}' \
  --raw-field=query='
    query($owner: String!, $name: String!, $endCursor: String) {
      repository(owner: $owner, name: $name) {
        pullRequests(states: OPEN, baseRefName: "main", first: 50, after: $endCursor) {
          nodes {
            number
            changedFiles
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
    }' \
  --jq='.data.repository.pullRequests.nodes[] | {number, changedFiles, paths: [.files.nodes[]?.path]}' |
  while read -r pull_request; do
    number=$(jq '.number' <<< "$pull_request")
    if (($(jq '.changedFiles' <<< "$pull_request") > 100)); then
      paths=$(gh api --paginate "repos/{owner}/{repo}/pulls/$number/files?per_page=100" --jq='.[].filename')
    else
      paths=$(jq --raw-output '.paths[]' <<< "$pull_request")
    fi
    if grep --quiet --extended-regexp "^ai-infrastructure/opentofu/(environments/production/$project|modules/$module)/" <<< "$paths"; then
      echo "$number"
    fi
  done |
  sort --numeric-sort
