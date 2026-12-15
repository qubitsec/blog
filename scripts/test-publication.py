"""Linux root rehearsal. All writes are under one disposable directory, no real checkout."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import time
import publication as pub


def reject(operation, reason):
    try:
        operation()
    except (RuntimeError, BlockingIOError, subprocess.CalledProcessError, FileNotFoundError):
        print('Rejected:',reason,flush=True)
        return
    raise RuntimeError('Expected failure: '+reason)


def make_site(path, version):
    for rel in pub.REQUIRED + ['ko/column/howto-artex-llm/index.html','js/plura/app.js']:
        dest = path/rel
        dest.parent.mkdir(parents=True,exist_ok=True)
        dest.write_text('blog.plura.io ux-topic '+version+' <script src="/js/plura/app.js"></script>')
        dest.chmod(0o644)
    for directory in [path]+[p for p in path.rglob('*') if p.is_dir()]:
        directory.chmod(0o755)


def check_manual(folder, receipt):
    # Use an isolated remote and a real Git fast-forward. No production network.
    remote = folder/'editor'
    subprocess.check_call(['git','clone','-q',str(pub.SITE),str(remote)])
    subprocess.check_call(['git','remote','add','origin',str(remote)])
    def commit(path):
        dest = remote/path
        dest.parent.mkdir(parents=True,exist_ok=True)
        dest.write_text('new post')
        subprocess.check_call(['git','-C',str(remote),'add',path])
        subprocess.check_call(['git','-C',str(remote),'-c','user.email=test@example.invalid',
                               '-c','user.name=Fixture','commit','-qm','fixture'])
    latest = pub.STATE/'latest'
    pub.record(latest,dict(receipt,manifest=pub.sha(folder/'manifest')))
    pub.require(pub.candidate() is None,'no-op expected')
    commit('content/ko/tech/post.md')
    commit('static/cdn/post.png')
    requested = pub.run('git','-C',remote,'rev-parse','HEAD')
    pub.require(pub.candidate()==requested,'wrong target')
    drift = pub.SITE/'public'/'drift'
    drift.touch()
    reject(pub.candidate,'changed public')
    drift.unlink()
    subprocess.check_call(['git','merge','--ff-only',requested])
    pub.require(pub.candidate()==requested,'must retry an unpublished build')
    commit('scripts/review.py')
    reject(pub.candidate,'unreviewed script')
    latest.unlink()
    print('PASS one-command candidate selection',flush=True)


def simulate(folder):
    pub.SITE = folder/'site'
    pub.STATE = folder/'state'
    pub.LOCK = folder/'lock'
    pub.BACKUPS = folder/'archives'
    pub.STATE.mkdir()
    bid = pub.NAME+'TEST0001'
    backup = pub.BACKUPS/bid
    backup.mkdir(parents=True,mode=0o700)
    stage = backup/'rehearsal'
    meta = stage/'metadata'
    meta.mkdir(parents=True)
    target = pub.SITE/'public'
    source = stage/'public'
    candidate = folder/'build'
    make_site(target,'old')
    make_site(source,'old')
    make_site(candidate,'new')
    (meta/'target').write_text(str(target))
    (meta/'backup-id').write_text(bid)
    before = pub.manifest(target)
    (meta/'public.sha256').write_bytes(before)
    archive = backup/'site.tar.gz'
    subprocess.check_call(['tar','-czf',str(archive),'-C',str(stage),'metadata','public'])
    digest = pub.sha(archive)
    os.chdir(str(pub.SITE))
    subprocess.check_call(['git','init','-q'])
    subprocess.check_call(['git','symbolic-ref','HEAD','refs/heads/main'])
    subprocess.check_call(['git','-c','user.email=test@example.invalid','-c','user.name=Fixture',
                           'commit','--allow-empty','-qm','local fixture'])
    receipt = dict(backup=bid,sha256=digest,commit=pub.run('git','rev-parse','HEAD'))
    with pub.locked(pub.LOCK):
        def race():
            with pub.locked(pub.LOCK):
                pass
        reject(race,'competing publisher')
        pub.verify_backup(bid,digest)
        reject(lambda: pub.verify_backup('../',digest),'path')
        reject(lambda: pub.verify_backup(bid,'0'*64),'hash')
        original = (source/'index.html').read_bytes()
        (source/'index.html').write_bytes(b'damaged')
        reject(lambda: pub.verify_backup(bid,digest),'damaged source')
        subprocess.check_call(['tar','-xzf',str(archive),'-C',str(stage)])
        pub.require((source/'index.html').read_bytes()==original,'fixture restore')
        reject(lambda: pub.synchronize(source,folder/'state'),'wrong target')
        (target/'link').symlink_to(pub.STATE)
        reject(lambda: pub.verify_backup(bid,digest),'unexpected symlink')
        (target/'link').unlink()
        pub.verify_backup(bid,digest)
        reject(lambda: pub.publish(receipt,source,pub.STATE),'incomplete build')
        pub.require(before==pub.manifest(target),'preflight touched public')
        pub.record(pub.STATE/'publishing',receipt)
        reject(pub.guard,'interruption record')
        (pub.STATE/'publishing').unlink()
        real_sync = pub.synchronize
        def broken(src,dst):
            if src==candidate:
                shutil.copyfile(str(src/'index.html'),str(dst/'index.html'))
                (dst/'residue').write_bytes(b'partial')
                raise RuntimeError('injected partial copy error')
            real_sync(src,dst)
        for case in ('partial','HTTP','success'):
            pub.synchronize = broken if case == 'partial' else real_sync
            def inspect(tree):
                if case=='HTTP' and pub.manifest(tree)!=before:
                    raise RuntimeError('injected HTTP mismatch')
                pub.require((tree/'ko/index.html').is_file(),'missing identity')
            pub.http=inspect
            if case=='success':
                pub.publish(receipt,source,candidate)
                pub.require(pub.manifest(target)==pub.manifest(candidate),'publication')
                pub.restore(receipt,source)
            else:
                reject(lambda:pub.publish(receipt,source,candidate),case)
                pub.require((pub.STATE/'restored').is_file(),'restore not verified')
            pub.require(pub.manifest(target)==before,'restored bytes differ')
            pub.require(pub.run('git','rev-parse','--abbrev-ref','HEAD')=='HEAD','old entry point allowed')
            reject(pub.guard,'STOP after '+case)
            for name in ('publishing','STOP','restored'):
                f=pub.STATE/name
                if f.exists():
                    f.unlink()
            subprocess.check_call(['git','symbolic-ref','HEAD','refs/heads/main'])
        print('PASS B-06 B-07 B-08',flush=True)
        (folder/'manifest').write_bytes(before)
        check_manual(folder, receipt)


if __name__=='__main__':
    pub.require(os.geteuid()==0,'Run as root to verify ownership on the isolated fixture')
    old=Path.cwd()
    with tempfile.TemporaryDirectory(prefix='publication-test-') as name:
        try:
            simulate(Path(name).resolve())
        finally:
            os.chdir(str(old))
