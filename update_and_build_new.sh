#!/usr/bin/env bash
# With no arguments, update the production checkout and publish. --build-only never touches Git or public.
set -Eeuo pipefail
umask 022
cd "$(dirname "$(realpath "$0")")"
root=$PWD
hugo_bin=${HUGO_BIN:-hugo}
python_bin=${PYTHON_BIN:-python3}
if ! command -v "$python_bin" >/dev/null && [[ -x /usr/libexec/platform-python ]]; then
  python_bin=/usr/libexec/platform-python
fi

build() {
  local output=$1 version
  version=$(<.hugo-version)
  [[ "$("$hugo_bin" version)" == "hugo v$version-"* ]] || {
    echo "Expected Hugo $version from .hugo-version" >&2
    exit 1
  }
  local module
  module=$(awk '$1=="require" && $2=="github.com/gohugo-ananke/ananke/v2" {print $2, $3}' go.mod)
  [[ -n "$module" ]] && grep -Fxq "# $module" _vendor/modules.txt || {
    echo "Ananke module does not match go.mod" >&2
    exit 1
  }
  "$hugo_bin" --environment production --destination "$output" --noBuildLock --printPathWarnings
  "$python_bin" scripts/check-production.py "$output"
}

if [[ $# == 2 && $1 == --build-only ]]; then
  dest=$(realpath "$2")
  [[ -d "$dest" && -z "$(find "$dest" -mindepth 1 -print -quit)" && "$dest" != "$root/public" ]] || {
    echo 'Provide a separate empty directory.' >&2
    exit 2
  }
  build "$dest"
  exit 0
fi
[[ $# == 0 ]] || { echo "Usage: $0 [--build-only EMPTY_DIR]" >&2; exit 2; }
command -v rsync >/dev/null
exec 9>/run/lock/plura-blog-publication.lock
flock -n 9
[[ "$(git symbolic-ref --short HEAD)" == main ]]
git diff --quiet && git diff --cached --quiet || { echo 'Tracked edits must be saved first.' >&2; exit 1; }
git fetch --no-tags origin refs/heads/main:refs/remotes/origin/main
git merge --ff-only origin/main
[[ "$(git rev-parse HEAD)" == "$(git rev-parse origin/main)" ]]
output=$(mktemp -d "$root/.public-build.XXXXXXXX")
trap 'rm -rf -- "$output"' EXIT
build "$output"
[[ ! -L "$root/public" ]]
mkdir -p "$root/public"
# A private mktemp directory must not propagate mode 0700 to the web root.
rsync -a --delay-updates --delete-delay --chmod=D755,F644 "$output/" "$root/public/"
if command -v restorecon >/dev/null; then restorecon -R "$root/public"; fi
echo "Published $(git rev-parse HEAD)"
