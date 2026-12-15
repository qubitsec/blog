"""Receive backup B on the operator PC over an outbound SSH session."""
import argparse
import datetime
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys


def receive(stream, folder, header):
    match = re.fullmatch(
        rb'PLURA2 /var/(backups-plura-p2-B-[A-Za-z0-9]{8}) ([0-9a-f]{64}) '
        rb'([1-9][0-9]*) ([0-9a-f]{40}) ([1-9][0-9]*)\n', header)
    if not match:
        raise ValueError('Invalid server receipt')
    bid, digest, size, head, count = [x.decode('ascii') for x in match.groups()]
    dest = folder/bid
    dest.mkdir(mode=0o700)
    (dest/'receipt.txt').write_bytes(header)
    remaining = int(size)
    if shutil.disk_usage(str(dest)).free < remaining + 1024**2:
        raise OSError('Insufficient PC disk space')
    partial = dest/'site.tar.gz.partial'
    print('Receiving',bid,size,'bytes',flush=True)
    with partial.open('xb') as output:
        while remaining:
            chunk = stream.read(min(remaining,1024**2))
            if not chunk:
                raise OSError('Transfer interrupted')
            output.write(chunk)
            remaining -= len(chunk)
        output.flush()
        os.fsync(output.fileno())
    check = hashlib.sha256()
    with partial.open('rb') as saved:
        for chunk in iter(lambda: saved.read(1024**2), b''):
            check.update(chunk)
    if partial.stat().st_size != int(size) or check.hexdigest() != digest:
        raise ValueError('Desktop size or checksum mismatch')
    partial.rename(dest/'site.tar.gz')
    verified = dict(backup=bid,server='/var/'+bid,desktop=str(dest),bytes=int(size),
                    sha256=digest,head=head,files=int(count),
                    verified=datetime.datetime.now(datetime.timezone.utc).isoformat())
    (dest/'verified.json').write_text(json.dumps(verified,indent=2)+'\n',encoding='utf8')
    print('Desktop copy verified:',dest,flush=True)
    return ('VERIFIED '+bid+' '+size+' '+digest+'\n').encode('ascii')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('host',help='SSH host with a previously verified host key')
    parser.add_argument('directory',type=Path,help='Private PC folder outside the repository')
    parser.add_argument('--known-hosts',type=Path)
    args = parser.parse_args()
    folder = args.directory.resolve()
    folder.mkdir(parents=True,mode=0o700,exist_ok=True)
    ssh = ['ssh','-T','-o','StrictHostKeyChecking=yes','-o','ForwardAgent=no',
           '-o','ClearAllForwardings=yes','-o','ServerAliveInterval=20']
    if args.known_hosts:
        ssh += ['-o','UserKnownHostsFile="'+args.known_hosts.resolve().as_posix()+'"']
    ssh += ['--',args.host,'cd /usr/share/nginx/html/blog && bash update_and_build_new.sh receiver']
    process = subprocess.Popen(ssh,stdin=subprocess.PIPE,stdout=subprocess.PIPE)
    try:
        if process.stdout.readline(128) != b'READY\n':
            raise OSError('Could not open the server receiver')
        print('Ready. Run ./update_and_build_new.sh on the server. Ctrl+C to stop.',flush=True)
        while True:
            header = process.stdout.readline(256)
            if not header:
                raise OSError('SSH disconnected')
            ack = receive(process.stdout,folder,header)
            process.stdin.write(ack)
            process.stdin.flush()
    finally:
        process.terminate()
        process.wait()


if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        pass
    except (OSError, ValueError) as exc:
        sys.exit('Backup receiver stopped: '+str(exc))
