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
import select
import shutil
import socket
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
        yield fp.fileno()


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


def check_checkout():
    guard()
    require(run('git','rev-parse','--abbrev-ref','HEAD') == 'main','Expected main')
    require(not run('git','status','--porcelain','-uno'),'Save tracked edits before publishing')
    require(not run('git','ls-files','--others','--exclude-standard','--','layouts','assets','data',
                    'content','static','i18n','_vendor','scripts'),'Review untracked build inputs')


def fetch_main():
    subprocess.check_call(['git','fetch','--no-tags','origin','refs/heads/main:refs/remotes/origin/main'])
    return run('git','rev-parse','origin/main')


def candidate():
    check_checkout()
    head = run('git','rev-parse','HEAD')
    target = fetch_main()
    require(run('git','merge-base',head,target) == head, 'Expected a fast-forward to origin/main')
    latest = json.loads((STATE/'latest').read_text())
    validate_tree(SITE/'public')
    require(hashlib.sha256(manifest(SITE/'public')).hexdigest() == latest['manifest'],
            'Live files differ from the last publication. Review public before proceeding.')
    if latest['commit'] == target == head:
        print('Already published:',target,flush=True)
        return None
    # Only auto-select editorial updates. A new executable or template requires review.
    changes = run('git','diff','--raw','--no-renames','-z',head,target,'--')
    fields = changes.rstrip('\0').split('\0') if changes else []
    for entry, path in zip(fields[::2],fields[1::2]):
        require(path.startswith(('content/', 'static/')) and
                entry.split()[1] in ('100644','000000'),
                'Review non-content changes with explicit publish: '+path)
    print('Selected origin/main:',target,flush=True)
    return target


def receiver():
    # Only the SSH session sees the archive. No TCP listener or PC login on the server.
    path = STATE/'desktop.sock'
    with locked(STATE/'desktop.lock'), socket.socket(socket.AF_UNIX) as listener:
        if path.is_socket():
            path.unlink()
        listener.bind(str(path))
        try:
            listener.listen(1)
            print('READY',flush=True)
            while True:
                if sys.stdin in select.select([listener,sys.stdin],[],[])[0]:
                    return
                with listener.accept()[0] as conn:
                    conn.settimeout(900)
                    conn.sendall(b'READY\n')
                    with conn.makefile('rb') as src:
                        shutil.copyfileobj(src,sys.stdout.buffer,1024**2)
                    sys.stdout.buffer.flush()
                    if not select.select([sys.stdin],[],[],180)[0]:
                        raise RuntimeError('Desktop acknowledgement timed out')
                    conn.sendall(sys.stdin.buffer.readline(160))
        finally:
            path.unlink()


def snapshot(lock_fd, pc):
    print('Creating and rehearsing a fresh backup B...', flush=True)
    header = subprocess.check_output(['bash','scripts/backup-public.sh','--lock-fd',str(lock_fd)],
                                     pass_fds=(lock_fd,)).decode('ascii').strip()
    result = re.fullmatch(r'PLURA2 /var/('+NAME+r'[A-Za-z0-9]{8}) ([0-9a-f]{64}) '
                          r'([1-9][0-9]*) ([0-9a-f]{40}) ([1-9][0-9]*)',header)
    require(result,'Missing or invalid backup receipt')
    bid, digest, size, head, count = result.groups()
    folder = BACKUPS/bid
    archive_path = folder/'site.tar.gz'
    require(head == run('git','rev-parse','HEAD') and archive_path.resolve() == archive_path and
            archive_path.stat().st_size == int(size),'Stale or incomplete backup')
    (folder/'receipt.txt').write_text(header+'\n')
    print('Backup B:',folder,'SHA-256:',digest,flush=True)
    print('Waiting for Desktop copy verification...',flush=True)
    pc.settimeout(900)
    pc.sendall((header+'\n').encode('ascii'))
    with archive_path.open('rb') as archive:
        require(pc.sendfile(archive) == int(size),'Incomplete transfer')
    pc.shutdown(socket.SHUT_WR)
    with pc.makefile('rb') as reply:
        require(reply.readline(160) == ('VERIFIED '+bid+' '+size+' '+digest+'\n').encode('ascii'),
                'Desktop verification missing or incorrect')
    record(folder/'verified.json',dict(backup=bid,sha256=digest,bytes=int(size),
                                       files=int(count),desktop_ack=stamp()))
    print('Desktop copy verified.',flush=True)
    return bid, digest


def deploy(args, source, metadata):
    check_checkout()
    require(re.fullmatch('[0-9a-f]{40}',args.commit or ''),'Expected approved SHA')
    require(run('git','rev-parse','HEAD') == (metadata/'HEAD').read_text().split()[0], 'Refresh B for this checkout')
    require(manifest(SITE/'public') == (metadata/'public.sha256').read_bytes(),'Refresh B for current public')
    subprocess.check_call(['tar','-dzf',str(metadata/'nginx.tar.gz'),'-C','/etc'])
    http(SITE/'public')
    require(fetch_main() == args.commit,'Remote moved; review commit and refresh B')
    subprocess.check_call(['git','merge','--ff-only',args.commit])
    require(run('git','rev-parse','HEAD') == args.commit,'Unexpected revision')
    with tempfile.TemporaryDirectory(dir=str(STATE),prefix='build-') as tmp:
        print('Building and checking',args.commit,flush=True)
        subprocess.check_call(['bash','update_and_build_new.sh','--build-only',tmp])
        subprocess.check_call([sys.executable,'scripts/check-phase2.py',tmp])
        require(manifest(SITE/'public') == (metadata/'public.sha256').read_bytes(),'Stale backup B')
        require(run('git','rev-parse','HEAD') == args.commit,'Unexpected source change')
        if args.action == 'manual':
            check_checkout()
            require(fetch_main() == args.commit,'Remote changed during build. Review and retry.')
        receipt = dict(backup=args.backup,sha256=args.sha256,commit=args.commit,started=stamp())
        print('Publishing and checking live HTTP responses...',flush=True)
        publish(receipt,source,Path(tmp))


def main():
    os.umask(0o077)
    os.environ['PYTHONDONTWRITEBYTECODE'] = '1'
    parser = argparse.ArgumentParser()
    parser.add_argument('action',choices=['manual','receiver','publish','restore','dry-run','status'])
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
    if args.action == 'receiver':
        return receiver()
    with locked(LOCK) as lock_fd:
        if args.action == 'status':
            for name in ('STOP','publishing','latest','restored'):
                if (STATE/name).exists():
                    print(name,(STATE/name).read_text())
            guard()
            return
        if args.action == 'manual':
            require(not any((args.backup,args.sha256,args.commit)), 'Unexpected manual arguments')
            args.commit = candidate()
            if not args.commit:
                return
            with socket.socket(socket.AF_UNIX) as pc:
                pc.settimeout(10)
                try:
                    pc.connect(str(STATE/'desktop.sock'))
                    with pc.makefile('rb') as greeting:
                        require(greeting.readline(16) == b'READY\n','Desktop receiver not ready')
                except OSError as exc:
                    raise RuntimeError('Start scripts/desktop_backup.py on the PC first.') from exc
                args.backup, args.sha256 = snapshot(lock_fd,pc)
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
    try:
        main()
    except BlockingIOError:
        sys.exit('Publication busy. Check status after the other job finishes.')
    except (RuntimeError, OSError, subprocess.CalledProcessError, ValueError, KeyError) as exc:
        sys.exit('Publication stopped: '+str(exc))
