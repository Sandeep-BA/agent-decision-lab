#!/usr/bin/env bash
# release_inputs.sh: resolve each approved branch once, then work only with commit ids.
set -euo pipefail
: > release-inputs.txt
while read -r branch; do
  sha=$(git ls-remote --exit-code origin "refs/heads/$branch" | cut -f1)
  echo "$branch $sha" >> release-inputs.txt
done < approved-branches.txt
# Fetch the recorded commits by id; a branch that moves afterwards cannot change the release.
git fetch --no-tags origin $(cut -d' ' -f2 release-inputs.txt)
git switch -c "release/$(date +%Y-%m-%d)" origin/main
while read -r branch sha; do
  git merge --no-ff -m "Merge $branch at $sha" "$sha"
done < release-inputs.txt
