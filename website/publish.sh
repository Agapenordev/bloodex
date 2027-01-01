#!/bin/sh
# Build the website and push it to the gh-pages branch of the repository given as a remote name.
set -eu
cd "$(dirname "$0")/.."
python3 website/build.py
[ -n "${NO_DOMAIN:-}" ] || echo bloodex.org > website/dist/CNAME
export GIT_DIR="$(git rev-parse --absolute-git-dir)" GIT_INDEX_FILE="$(mktemp -u)"
(cd website/dist && git --work-tree=. add -A -f .)
commit=$(git commit-tree "$(git write-tree)" -m "Website")
rm -f "$GIT_INDEX_FILE"
git push --force "${1:-public}" "$commit:refs/heads/gh-pages"
