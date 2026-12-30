#!/usr/bin/env bash
# Local rehearsal only. The source repository and remote settings are never changed.
set -euo pipefail
if [[ $# != 2 ]]; then
  echo 'Usage: bash tools/release/clean-start.sh REVIEWED_COMMIT NEW_DIRECTORY' >&2
  exit 2
fi
source_commit=$(git rev-parse --verify --end-of-options "$1^{commit}")
tree=$(git rev-parse "$source_commit^{tree}")
dest=$2
# A new directory and a new Git index prevent copying local metadata or ignored files.
mkdir -- "$dest"
dest=$(cd "$dest" && pwd -P)
git archive --format=tar "$source_commit" | tar -xf - -C "$dest"
(
  unset GIT_DIR GIT_WORK_TREE GIT_INDEX_FILE GIT_COMMON_DIR GIT_OBJECT_DIRECTORY GIT_ALTERNATE_OBJECT_DIRECTORIES
  cd "$dest"
  git init -q --initial-branch=main
  git -c core.autocrlf=false add -f -- .
  test "$(git write-tree)" = "$tree" || { echo 'Tree mismatch. Stop and inspect the export.' >&2; exit 1; }
  git commit -q -m "Initial Idemify developer preview"
  test "$(git rev-parse 'HEAD^{tree}')" = "$tree"
  test "$(git rev-list --all --count)" = 1
  test -z "$(git remote)"
  test -z "$(git status --porcelain)"
  echo "Verified one local root commit with tree $tree and no remotes."
)
