#!/usr/bin/env bash
# PLURA Blog | 서버 전용 게시 (root)
# /root/update_and_build_new.sh 로 설치합니다. blog 안의 Git 파일은 그대로 둡니다.
# 검증된 1cc4051c까지의 화면 변경과 그 이후의 글·이미지를 게시합니다.
# 게시 전 서버에 백업 B를 새로 만들고 별도 경로 복원, 해시와 HTTP를 검증합니다.
# PC 연결이나 Desktop 사본이 필요하지 않습니다.
# bash /root/update_and_build_new.sh
# 마지막 게시 기록만 확인할 때
# bash /root/update_and_build_new.sh status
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
publish_server() {
  cd /usr/share/nginx/html/blog
  # These three files are identical in the installed and reviewed revisions.
  if ! sha256sum --check --status <<'SUMS'
b42953f117aaa517102c1dc677be3f03c00b0e9ee105757c2070c51b08180540  scripts/publication.py
3e1a59d93df867fa50333401c0f7d7ccb29694f5a7bac5e6e30fd3d69b92f43b  scripts/backup-public.sh
8c94862d1a28b8eba7a8ccb65842bb618b06d1ac1ad34ce954c15aa5b825e584  update_and_build_new.sh
SUMS
  then
    echo 'Publication stopped: unexpected publishing tools. Keep the standalone script in /root.' >&2
    exit 1
  fi
  # The existing entry point checks root, the checkout, nginx and state permissions.
  "$python_bin" scripts/publication.py status >/dev/null
  exec "$python_bin" -I -B - <<'PY'
import argparse
import hashlib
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

REVIEWED = '1cc4051cd3dcd2571181c0e7e300c3009c6cf6be'


def select_target():
    # Keep the checkout, live manifest and fast-forward guards from pub.candidate().
    pub.check_checkout()
    head = pub.run('git', 'rev-parse', 'HEAD')
    target = pub.fetch_main()
    latest = json.loads((pub.STATE / 'latest').read_text())
    last = latest['commit']
    pub.require(re.fullmatch('[0-9a-f]{40}', last) and
                pub.run('git', 'merge-base', last, head) == last and
                pub.run('git', 'merge-base', head, target) == head,
                'Review the last publication, local main and origin/main history.')
    live = pub.SITE / 'public'
    pub.validate_tree(live)
    pub.require(hashlib.sha256(pub.manifest(live)).hexdigest() == latest['manifest'],
                'Live files differ from the last publication. Review public before proceeding.')
    if last == head == target:
        print('Already published:', target, flush=True)
        return None

    # The only non-editorial release allowed here is this exact reviewed tree.
    # Check the full delta from it, even if an operator already pulled new files.
    pub.require(pub.run('git', 'merge-base', REVIEWED, target) == REVIEWED,
                'origin/main must include the reviewed release ' + REVIEWED)
    changes = subprocess.check_output(['git', 'diff', '--raw', '--no-renames',
                                       '-z', REVIEWED, target, '--']).split(b'\0')
    for meta, name in zip(changes[::2], changes[1::2]):
        path = name.decode('utf8')
        image = path.lower().endswith(('.jpg', '.jpeg', '.png', '.gif', '.webp',
                                       '.avif', '.svg', '.ico'))
        article = path.startswith('content/') and path.lower().endswith(('.md', '.markdown'))
        pub.require(meta.split()[1] in (b'100644', b'000000') and
                    (article or (image and path.startswith(('content/', 'static/')))),
                    'Review this change with explicit publish: ' + repr(path))
    print('Selected origin/main:', target, flush=True)
    return target


def publish():
    with pub.locked(pub.LOCK) as fd:
        target = select_target()
        if target is None:
            return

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
                   reviewed=REVIEWED, scope='server-only', desktop_verified=False))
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
    publish_server
  fi
fi
exec "$python_bin" scripts/publication.py "$@"
