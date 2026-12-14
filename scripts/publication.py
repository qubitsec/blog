"""One owner for the PLURA publication lock. Linux, Python 3.6+."""
import argparse
import contextlib
import datetime
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import time
from urllib.parse import quote

SITE = Path('/usr/share/nginx/html/blog')
STATE = Path('/var/lib/plura-blog-publication')
LOCK = Path('/run/lock/plura-blog-publication.lock')
BACKUPS = Path('/var')
NAME = 'backups-plura-p2-B-'
REQUIRED = ['index.html', 'ko/tags/pqc/index.html',
            'ko/column/pqc-letsencrypt-haproxy-two-stage/index.html',
            'ko/respond/java4shell-waf-get-post-put/java4shell-waf-rules.zip']
REQUIRED += [lang+'/'+path for lang in ('ko', 'en', 'ja')
             for path in ('index.html', 'search/index.html', '_search/meta.json', 'index.xml', 'sitemap.xml')]


def require(ok, message):
    if not ok:
        raise RuntimeError(message)


def run(*args):
    return subprocess.check_output([str(x) for x in args]).decode('utf8').strip()


def sha(file):
    h = hashlib.sha256()
    with file.open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024*1024), b''):
            h.update(chunk)
    return h.hexdigest()


@contextlib.contextmanager
def locked(path):
    with path.open('a') as fp:
        fcntl.flock(fp.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        yield


def validate_tree(path):
    require(path.resolve() == path and path.is_dir(), 'Unsafe directory: '+str(path))
    require(not run('find', path, '!', '-type', 'd', '!', '-type', 'f', '-print', '-quit'),
            'Links or non-regular files in '+str(path))


def record(path, obj):
    temp = path.with_suffix('.tmp')
    with temp.open('w') as f:
        json.dump(obj, f, sort_keys=True)
        f.flush()
        os.fsync(f.fileno())
    os.replace(str(temp), str(path))
    sync_dir(path.parent)


def sync_dir(directory):
    fd = os.open(str(directory), os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def assets(tree):
    paths = list(REQUIRED)
    for lang in ('ko', 'ja', 'en'):
        html = (tree/lang/'index.html').read_text(encoding='utf8')
        require('blog.plura.io' in html and 'ux-topic' in html, 'Wrong site')
        paths += re.findall(r'(?:href|src)="/((?:css|js/plura|ananke/css)/[^"]+\.(?:js|css))"', html)
    for page in ['ko/column/howto-artex-llm/', 'ko/column/pqc-letsencrypt-haproxy-two-stage/']:
        html = (tree/page/'index.html').read_text(encoding='utf8')
        paths += re.findall(r'(?:href|src)="/((?:ko/column/howto-artex-llm|js/plura)/[^"?#]+)"',html)
    if (tree/'ko/checklists/index.html').is_file():
        for lang in ('ko','en','ja'):
            paths.extend(lang+'/'+x for x in ['subscribe/index.html', 'updates/index.xml',
                         'checklists/index.html','reading-list/index.html','glossary/index.html'])
        paths.append('ko/checklists/pqc-transition/index.html')
        library = (tree/'ko/reading-list/index.html').read_text(encoding='utf8')
        paths += re.findall(r'data-index="/(js/plura/[^"]+\.json)"',library)
    return sorted({p for p in paths if not p.endswith('/') and '..' not in p.split('/')})


def http(tree):
    paths = assets(tree)
    for rel in paths:
        response = subprocess.check_output(['curl','--noproxy','*','--fail','-sS','-H','Host: blog.plura.io',
            '--max-time','15','--write-out','\n%{http_code} %{content_type}',
            'http://127.0.0.1/'+quote(rel)])
        data, result = response.rsplit(b'\n',1)
        require(result.startswith(b'200 ') and data == (tree/rel).read_bytes(), 'HTTP mismatch: '+rel)
        if rel.endswith('.xml'):
            require(b'xml' in result.lower(), 'RSS MIME: '+rel)
    print('HTTP bytes and XML MIME checked',len(paths),flush=True)


def synchronize(source, target, dry=False):
    validate_tree(source)
    validate_tree(target)
    require(target == SITE/'public' and source != target and target not in source.parents and
            source not in target.parents, 'Unexpected public target')
    args = ['rsync','-ac','--delay-updates','--delete-delay','--chmod=D755,F644']
    if dry:
        args += ['-ni']
    subprocess.check_call(args+[str(source)+'/',str(target)+'/'])
    if dry:
        return
    subprocess.check_call(['restorecon','-R',str(target)])
    require(not run('rsync','-naci','--delete','--chmod=D755,F644',str(source)+'/',str(target)+'/'),
            'Post-copy differences')
    require(not run('find',target,'(', '!', '-user','root','-o','!', '-group','root','-o',
                    '-type','d','!', '-perm','0755','-o','-type','f','!', '-perm','0644',')',
                    '-print','-quit'), 'Permission differences')
    if run('getenforce') == 'Enforcing':
        require(not run('restorecon','-nRv',target), 'SELinux differences')


def verify_backup(bid, digest):
    require(re.fullmatch(NAME+r'[a-zA-Z0-9]{8}',bid) and re.fullmatch('[0-9a-f]{64}',digest),
            'Invalid backup ID or SHA')
    folder = BACKUPS/bid
    require(folder.resolve() == folder and run('stat','-c','%u:%a',folder) == '0:700','Backup permissions')
    archive = folder/'site.tar.gz'
    require(archive.resolve() == archive and sha(archive) == digest,'Invalid archive checksum')
    source = folder/'rehearsal/public'
    validate_tree(source)
    metadata = folder/'rehearsal/metadata'
    validate_tree(metadata)
    # Bind the already rehearsed tree to the exact archive received on Desktop.
    subprocess.check_call(['tar','--compare','--gzip','--file',str(archive),
                           '--directory',str(folder/'rehearsal')])
    require((metadata/'backup-id').read_text().strip() == bid and
            (metadata/'target').read_text().strip() == str(SITE/'public'), 'Backup does not match target')
    expected = (metadata/'public.sha256').read_bytes()
    require(expected == manifest(source), 'Backup manifest mismatch')
    require(all((source/p).is_file() for p in assets(source)), 'Missing site identity')
    validate_tree(SITE/'public')
    return source, metadata


def manifest(tree):
    return subprocess.check_output(['bash','-o','pipefail','-c',
        'find . -type f -print0 | LC_ALL=C sort -z | xargs -0 sha256sum'],cwd=str(tree))


def guard():
    for name in ('STOP','publishing'):
        path = STATE/name
        require(not path.exists(), 'Publication blocked. Review '+str(path)+' and restore its recorded B.')


def detach():
    # The predecessor requires branch main. A detached checkout also blocks that
    # script if it is restored over the new one, even after a server restart.
    if run('git','rev-parse','--abbrev-ref','HEAD') == 'main':
        subprocess.check_call(['git','update-ref','--no-deref','HEAD',run('git','rev-parse','HEAD')])
    require(run('git','rev-parse','--abbrev-ref','HEAD') == 'HEAD','Expected detached checkout')


def restore(receipt, source):
    start = time.monotonic()
    record(STATE/'STOP',receipt)
    detach()
    synchronize(source,SITE/'public')
    http(SITE/'public')
    record(STATE/'restored',dict(receipt,seconds=time.monotonic()-start,restored=stamp()))
    print('B restored; STOP retained. Seconds:',round(time.monotonic()-start,2),flush=True)


def stamp():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def publish(receipt, source, output):
    guard()
    validate_tree(output)
    require(all((output/p).is_file() for p in assets(output)), 'Incomplete candidate')
    record(STATE/'publishing',receipt)
    detach()
    try:
        synchronize(output,SITE/'public')
        http(SITE/'public')
        require(run('git','rev-parse','main') == receipt['commit'],'Unexpected main')
        subprocess.check_call(['git','symbolic-ref','HEAD','refs/heads/main'])
        record(STATE/'latest',dict(receipt,completed=stamp(),manifest=hashlib.sha256(manifest(output)).hexdigest()))
        (STATE/'publishing').unlink()
        sync_dir(STATE)
        print('Published', (STATE/'latest').read_text(),flush=True)
    except BaseException:
        print('Publication failed; restoring verified B',file=sys.stderr,flush=True)
        try:
            restore(receipt,source)
        except BaseException:
            print('RECOVERY FAILED. STOP retained. Manual recovery required.',file=sys.stderr)
            raise
        raise


def deploy(args, source, metadata):
    guard()
    require(run('git','rev-parse','--abbrev-ref','HEAD') == 'main','Expected main')
    require(not run('git','status','--porcelain','-uno'),'Save tracked edits before publishing')
    require(not run('git','ls-files','--others','--exclude-standard','--','layouts','assets','data',
                    'content','static','i18n','_vendor','scripts'),'Review untracked build inputs')
    require(re.fullmatch('[0-9a-f]{40}',args.commit or ''),'Expected approved SHA')
    require(run('git','rev-parse','HEAD') == (metadata/'HEAD').read_text().split()[0], 'Refresh B for this checkout')
    require(manifest(SITE/'public') == (metadata/'public.sha256').read_bytes(),'Refresh B for current public')
    subprocess.check_call(['tar','-dzf',str(metadata/'nginx.tar.gz'),'-C','/etc'])
    http(SITE/'public')
    subprocess.check_call(['git','fetch','--no-tags','origin','refs/heads/main:refs/remotes/origin/main'])
    require(run('git','rev-parse','origin/main') == args.commit,'Remote moved; review commit and refresh B')
    subprocess.check_call(['git','merge','--ff-only',args.commit])
    require(run('git','rev-parse','HEAD') == args.commit,'Unexpected revision')
    with tempfile.TemporaryDirectory(dir=str(STATE),prefix='build-') as tmp:
        subprocess.check_call(['bash','update_and_build_new.sh','--build-only',tmp])
        subprocess.check_call([sys.executable,'scripts/check-phase2.py',tmp])
        require(manifest(SITE/'public') == (metadata/'public.sha256').read_bytes(),'Stale backup B')
        require(run('git','rev-parse','HEAD') == args.commit,'Unexpected source change')
        receipt = dict(backup=args.backup,sha256=args.sha256,commit=args.commit,started=stamp())
        publish(receipt,source,Path(tmp))


def main():
    os.umask(0o077)
    os.environ['PYTHONDONTWRITEBYTECODE'] = '1'
    parser = argparse.ArgumentParser()
    parser.add_argument('action',choices=['publish','restore','dry-run','status'])
    parser.add_argument('backup',nargs='?')
    parser.add_argument('sha256',nargs='?')
    parser.add_argument('commit',nargs='?')
    args = parser.parse_args()
    require(os.geteuid()==0 and Path.cwd()==SITE and SITE.resolve()==SITE and
            Path(run('git','rev-parse','--show-toplevel'))==SITE,'Unexpected checkout or account')
    require('root '+str(SITE/'public')+';' in Path('/etc/nginx/conf.d/blog.plura.conf').read_text(),
            'Verify nginx root')
    STATE.mkdir(mode=0o700,exist_ok=True)
    require(STATE.resolve()==STATE and run('stat','-c','%u:%a',STATE)=='0:700','Unsafe state directory')
    with locked(LOCK):
        if args.action == 'status':
            for name in ('STOP','publishing','latest','restored'):
                if (STATE/name).exists():
                    print(name,(STATE/name).read_text())
            guard()
            return
        if args.action == 'publish':
            guard()
        require(args.backup and args.sha256,'Supply the backup ID and verified Desktop SHA-256')
        source,metadata = verify_backup(args.backup,args.sha256)
        if args.action == 'dry-run':
            synchronize(source,SITE/'public',True)
        elif args.action == 'restore':
            receipt = next((json.loads((STATE/key).read_text()) for key in
                           ('publishing','STOP','latest') if (STATE/key).exists()),{})
            require(receipt.get('backup') == args.backup and receipt.get('sha256') == args.sha256,
                    'Not the B recorded for this deployment')
            restore(receipt,source)
        else:
            require(shutil.disk_usage(str(STATE)).free > 3*1024**3, 'Insufficient space')
            deploy(args,source,metadata)


if __name__ == '__main__':
    main()
