#!/usr/bin/env bash
# PLURA Blog | 글·이미지 게시용 (운영 서버에서 root로 실행)
# 1. 처음 한 번만 다음 줄의 괄호를 포함한 명령을 실행합니다. 각 명령 앞의 #은 빼세요.
# (cd /usr/share/nginx/html/blog && git fetch --no-tags origin refs/heads/fix/editorial-server-backup && umask 077 && set -C && git show FETCH_HEAD:update_and_build_new.sh > /root/update_and_build_new.sh)
# 2. 글과 이미지를 게시할 때마다 아래 명령을 사용하세요. blog 안의 원본은 그대로 둡니다.
# bash /root/update_and_build_new.sh
# 3. 마지막 게시 기록을 확인할 때만 아래 명령을 사용하세요.
# bash /root/update_and_build_new.sh status
# 게시 전에 서버에 새 백업 B를 만들고 별도 복원·해시·HTTP를 검증합니다.
# Desktop 사본은 생략합니다. 양쪽 사본이 필요하면 수신기를 열고 manual 인자를 사용하세요.
# 변경이 없으면 Already published, 게시가 끝나면 Published가 표시됩니다.
# The build-only path never enters the publication lock or updates Git.
set -Eeuo pipefail
umask 022
cd "$(dirname "$(realpath "$0")")"
if [[ ! -f .hugo-version || ! -f scripts/publication.py ]]; then
  cd /usr/share/nginx/html/blog
fi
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
publish_editorial() {
  cd /usr/share/nginx/html/blog
  # The existing entry point checks root, the checkout, nginx and state permissions.
  "$python_bin" scripts/publication.py status >/dev/null
  exec "$python_bin" -I -B - <<'PY'
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

os.umask(0o077)
sys.path.insert(0, str(Path.cwd() / 'scripts'))
import publication as pub


def publish():
    with pub.locked(pub.LOCK) as fd:
        target = pub.candidate()
        if target is None:
            return

        # Include anything already pulled locally since the previous publication.
        last = json.loads((pub.STATE / 'latest').read_text())['commit']
        pub.require(re.fullmatch('[0-9a-f]{40}', last) and
                    pub.run('git', 'merge-base', last, target) == last,
                    'Review the previous publication and Git history.')
        changes = subprocess.check_output(['git', 'diff', '--raw', '--no-renames',
                                           '-z', last, target, '--']).split(b'\0')
        for meta, name in zip(changes[::2], changes[1::2]):
            path = name.decode('utf8')
            image = path.lower().endswith(('.jpg', '.jpeg', '.png', '.gif', '.webp',
                                           '.avif', '.svg', '.ico'))
            article = path.startswith('content/') and path.lower().endswith(('.md', '.markdown'))
            pub.require(meta.split()[1] in (b'100644', b'000000') and
                        (article or (image and path.startswith(('content/', 'static/')))),
                        'Review this change with explicit publish: ' + repr(path))

        print('Creating server backup B. No Desktop copy will be made.', flush=True)
        header = subprocess.check_output(['bash', 'scripts/backup-public.sh', '--lock-fd', str(fd)],
                                         pass_fds=(fd,)).decode('ascii').strip()
        match = re.fullmatch(r'PLURA2 /var/(' + pub.NAME + r'[A-Za-z0-9]{8}) ([0-9a-f]{64}) '
                             r'([1-9][0-9]*) ([0-9a-f]{40}) ([1-9][0-9]*)', header)
        pub.require(match, 'Missing or invalid backup receipt.')
        bid, digest, size, head, count = match.groups()
        folder = pub.BACKUPS / bid
        source, metadata = pub.verify_backup(bid, digest)
        pub.require(head == pub.run('git', 'rev-parse', 'HEAD') and
                    (folder / 'site.tar.gz').stat().st_size == int(size) and
                    (metadata / 'public.sha256').read_bytes().count(b'\n') == int(count),
                    'Backup receipt mismatch.')
        (folder / 'receipt.txt').write_text(header + '\n')
        pub.record(folder / 'verified.json', dict(backup=bid, sha256=digest, bytes=int(size),
                   files=int(count), head=head, target=target, verified=pub.stamp(),
                   scope='server-only', desktop_verified=False))
        print('Verified server backup:', folder, 'SHA-256:', digest, flush=True)
        pub.require(shutil.disk_usage(str(pub.STATE)).free > 3 * 1024**3, 'Insufficient space')
        # Keep both remote SHA checks, production/phase2 checks, rollback and STOP.
        args = argparse.Namespace(action='manual', backup=bid, sha256=digest, commit=target)
        pub.deploy(args, source, metadata)


try:
    publish()
except BlockingIOError:
    sys.exit('Publication busy. Check status after the other job finishes.')
except (RuntimeError, OSError, subprocess.CalledProcessError, ValueError, KeyError) as exc:
    sys.exit('Publication stopped: ' + str(exc))
PY
}

if [[ $# == 0 ]]; then
  if [[ -n ${PLURA_BACKUP_ID:-}${PLURA_BACKUP_SHA256:-}${PLURA_APPROVED_SHA:-} ]]; then
    # Keep the explicit, pinned deployment path. Never fall back on partial inputs.
    set -- publish "${PLURA_BACKUP_ID:-}" "${PLURA_BACKUP_SHA256:-}" "${PLURA_APPROVED_SHA:-}"
  else
    publish_editorial
  fi
fi
exec "$python_bin" scripts/publication.py "$@"
