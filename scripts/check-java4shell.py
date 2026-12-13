"""Check the downloadable WAF examples against the eight rows in the article. No execution or extraction."""
import hashlib
import json
from pathlib import Path
import re
import stat
import sys
from zipfile import ZipFile

root = Path(__file__).resolve().parents[1]
article = root / 'content/ko/respond/java4shell-waf-get-post-put.md'
filename = 'java4shell-waf-rules.zip'


def require(condition, message):
    if not condition:
        raise ValueError(message)


def verify(source, archive):
    table = source.read_text(encoding='utf-8').split('### 📦 규칙과 검증 자료', 1)[1].split('\n---', 1)[0]
    rows = re.findall(r'^\|\s*(\d+)\s*\|([^|]+)\|', table, re.M)
    require([int(i) for i, _ in rows] == list(range(1, 9)), 'Expected table rows 1 through 8')
    paths = [re.findall(r'`([^`]+)`', cell) for _, cell in rows]
    require([len(row) for row in paths] == [1] * 7 + [2], 'Check both files on the last row')
    expected = {p for row in paths for p in row}
    require(len(expected) == 9 and 'SHA256SUMS' in expected, 'Expected nine different files')
    prefix = Path(filename).stem + '/'
    with ZipFile(archive) as bundle:
        entries = bundle.infolist()
        require(len(entries) == len(expected), 'Unexpected number of archive entries')
        require({e.filename for e in entries} == {prefix + p for p in expected}, 'Path mismatch')
        require(all(not stat.S_ISLNK(e.external_attr >> 16) and not (e.flag_bits & 1)
                    for e in entries), 'Links or encrypted entries')
        require(sum(e.file_size for e in entries) < 8 * 1024 * 1024, 'Unexpected archive size')
        require(bundle.testzip() is None, 'ZIP CRC failure')
        manifest = bundle.read(prefix + 'SHA256SUMS').decode('utf-8').splitlines()
        require(len(manifest) == 8, 'Expected eight checksum entries')
        sums = {}
        for line in manifest:
            digest, name = line.split('  ', 1)
            sums[name] = digest
        require(set(sums) == expected - {'SHA256SUMS'}, 'Manifest paths differ')
        for name, digest in sums.items():
            require(hashlib.sha256(bundle.read(prefix + name)).hexdigest() == digest, name)
    return dict(name=archive.name, bytes=archive.stat().st_size,
                sha256=hashlib.sha256(archive.read_bytes()).hexdigest(),
                rows=paths, files=len(entries), checked=len(sums), crc='ok')


if __name__ == '__main__':
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else article.with_suffix('') / filename
    print(json.dumps(verify(article, path), indent=2))
