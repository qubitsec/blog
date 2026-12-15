#!/usr/bin/env bash
# The build-only path never enters the publication lock or updates Git.
set -Eeuo pipefail
umask 022
cd "$(dirname "$(realpath "$0")")"
root=$PWD
hugo_bin=${HUGO_BIN:-hugo}
python_bin=${PYTHON_BIN:-python3}
if ! command -v "$python_bin" >/dev/null && [[ -x /usr/libexec/platform-python ]]; then
  python_bin=/usr/libexec/platform-python
fi
export PYTHONDONTWRITEBYTECODE=1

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
  [[ -d "$dest" && -z "$(find "$dest" -mindepth 1 -print -quit)" && "$dest/" != "$root/public/"* ]] || {
    echo 'Provide a separate empty directory.' >&2
    exit 2
  }
  build "$dest"
  exit 0
fi
if [[ $# == 0 ]]; then
  if [[ -n ${PLURA_BACKUP_ID:-}${PLURA_BACKUP_SHA256:-}${PLURA_APPROVED_SHA:-} ]]; then
    # Keep the explicit, pinned deployment path. Never fall back on partial inputs.
    set -- publish "${PLURA_BACKUP_ID:-}" "${PLURA_BACKUP_SHA256:-}" "${PLURA_APPROVED_SHA:-}"
  else
    set -- manual
  fi
fi
exec "$python_bin" scripts/publication.py "$@"
