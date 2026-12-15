#!/usr/bin/env bash
set -Eeuo pipefail
umask 077
test "$(id -u)" = 0
# The one-command publisher holds this lock through the final HTTP checks.
# Duplicate the inherited descriptor before reusing fd 3 for the receipt.
lock=/run/lock/plura-blog-publication.lock
case "${1:-}" in
  --lock-fd)
    [[ $# == 2 && $2 =~ ^[0-9]+$ && /proc/self/fd/$2 -ef $lock ]] || exit 2
    exec 9>&"$2"
    ;;
  ''|--stream) exec 9>>"$lock" ;;
  *) echo 'Expected no arguments or --stream' >&2; exit 2 ;;
esac
exec 3>&1 1>&2
export LC_ALL=C.UTF-8
cd /usr/share/nginx/html/blog
test "$(pwd -P)" = "$(git rev-parse --show-toplevel)"
test "$(readlink -f public)" = "$PWD/public"
grep -Eq 'root[[:space:]]+/usr/share/nginx/html/blog/public;' /etc/nginx/conf.d/blog.plura.conf
test -d public
test -z "$(find public ! -type d ! -type f -print -quit)"
test "$(df -Pk /var|awk 'NR==2{print $4}')" -gt 6000000
# flock is reentrant for duplicates of the same open file description.
flock -w 30 9
test ! -e /var/lib/plura-blog-publication/STOP
test ! -e /var/lib/plura-blog-publication/publishing
test "$(git branch --show-current)" = main
git diff --quiet && git diff --cached --quiet || exit 1
nginx -t
systemctl is-active nginx
site=$PWD
dir=$(mktemp -d /var/backups-plura-p2-B-XXXXXXXX)
echo "Creating $dir"
test "$(stat -c '%u:%a' "$dir")" = 0:700
mkdir "$dir/metadata" "$dir/rehearsal"
d="$dir/metadata"
basename "$dir" > "$d/backup-id"
printf '%s/public\n' "$site" > "$d/target"
git status --porcelain -uall > "$d/status"
git diff --binary > "$d/unstaged.patch"
git diff --cached --binary > "$d/staged.patch"
git log -1 --format='%H %T' > "$d/HEAD"
git branch --show-current > "$d/branch"
date -Is > "$d/snapshot-time"
{ hugo version; nginx -v 2>&1; git version; rsync --version | sed -n '1p'; getenforce; grep ananke _vendor/modules.txt; } > "$d/versions"
stat -c '%n %a %u %g %C' public public/ko/index.html /etc/nginx/conf.d/blog.plura.conf > "$d/paths"
sha256sum "$(command -v hugo)" update_and_build_new.sh config.toml .hugo-version go.mod go.sum > "$d/inputs.sha256"
{ crontab -l 2>/dev/null | grep -E '/html/blog|update_and_build|plura-blog' || :; } > "$d/cron-blog"
{ grep -RIlE '/html/blog|update_and_build|plura-blog' /etc/cron.d /etc/cron.hourly /etc/cron.daily /etc/systemd/system /usr/lib/systemd/system 2>/dev/null || :; } > "$d/units"
if [ -s "$d/units" ]; then tar -czf "$d/scheduler.tar.gz" -T "$d/units"; fi
cp -a update_and_build_new.sh "$d/"
cp -a scripts/publication.py scripts/backup-public.sh "$d/"
tar -C /etc --acls --xattrs --selinux -czf "$d/nginx.tar.gz" nginx/nginx.conf nginx/mime.types nginx/default.d nginx/conf.d/blog.plura.conf
mkdir -p "$dir/rehearsal/settings"
tar -xzf "$d/nginx.tar.gz" -C "$dir/rehearsal/settings"
cmp /etc/nginx/nginx.conf "$dir/rehearsal/settings/nginx/nginx.conf"
cmp /etc/nginx/conf.d/blog.plura.conf "$dir/rehearsal/settings/nginx/conf.d/blog.plura.conf"
cmp update_and_build_new.sh "$d/update_and_build_new.sh"
cmp scripts/publication.py "$d/publication.py"
cmp scripts/backup-public.sh "$d/backup-public.sh"
git ls-files --others --exclude-standard -z -- layouts assets data content i18n scripts static themes _vendor update_and_build.sh update_and_build_new.sh.bak* analytic.txt install.sh '*.patch' mermaid_hotfix.sh | tar --null -czf "$d/local-inputs.tar.gz" -T -
mkdir "$dir/rehearsal/locals"
tar -xzf "$d/local-inputs.tar.gz" -C "$dir/rehearsal/locals"
tar -dzf "$d/local-inputs.tar.gz"
(cd public && find . -type f -print0 | sort -z | xargs -0 sha256sum) > "$d/public.sha256"
(cd public && find . -type f -printf '%s\t%p\n' | sort) > "$d/sizes.tsv"
echo 'Archiving live site and settings...'
tar --selinux --acls --xattrs -cf - public -C "$dir" metadata | gzip -1 > "$dir/site.tar.gz"
cd "$dir"
sha256sum site.tar.gz > SHA256SUMS
sha256sum --check SHA256SUMS
tar --selinux --acls --xattrs -xzf site.tar.gz -C rehearsal
(cd rehearsal/public && sha256sum --quiet --check ../metadata/public.sha256)
diff -qr metadata rehearsal/metadata
rsync -naHAXci --delete "$site/public/" rehearsal/public/ > differences
test ! -s differences
for path in ko/index.html en/index.html ja/index.html ko/index.xml ko/tags/pqc/index.html ko/column/pqc-letsencrypt-haproxy-two-stage/index.html; do
  curl -fsS --noproxy '*' -H 'Host: blog.plura.io' --max-time 10 "http://127.0.0.1/$path" | cmp - "rehearsal/public/$path"
done
tar -dzf site.tar.gz -C rehearsal
test "$(git -C "$site" rev-parse HEAD)" = "$(cut -d' ' -f1 metadata/HEAD)"
exec 9>&-
echo "Server restore verified."
printf 'PLURA2 %s %s %s %s %s\n' "$dir" "$(cut -d' ' -f1 SHA256SUMS)" "$(stat -c %s site.tar.gz)" "$(cut -d' ' -f1 metadata/HEAD)" "$(wc -l < metadata/public.sha256)" >&3
if [[ ${1:-} == --stream ]]; then
  cat site.tar.gz >&3
  echo "Transfer complete"
fi
