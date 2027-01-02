#!/usr/bin/env bash
set -e -u -o pipefail

# List the inputs that start the workflow jobs changed between HEAD^1 and HEAD
git diff --name-only --diff-filter=d HEAD^1 HEAD -- ':(glob).github/workflows/.*.yaml' | while read -r file; do
  yq --output-format=json . "$file" | jq --raw-output --slurpfile old <(git show "HEAD^1:$file" 2> /dev/null | yq --output-format=json .) '
    # What each job does, with the workflow settings and environment variables it uses
    def jobs:
      . as $workflow
      | (.jobs // {})
      | map_values(
          tostring as $text
          | {
              job: del(.if),
              workflow: (
                $workflow
                | del(.name, .on, .jobs)
                | (.env // empty) |= with_entries(select(.key as $name | $text | contains($name)))
              )
            }
        );
    ($old[0] | jobs) as $old_jobs
    | .jobs as $jobs
    | jobs
    | to_entries[]
    | select(.value != $old_jobs[.key])
    | $jobs[.key].if // ""
    | scan("inputs\\.([a-z0-9-]+)")[]
  '
done | sort --unique
