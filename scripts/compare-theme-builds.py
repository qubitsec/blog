"""Check two clean PLURA publish directories and print one baseline URL per line."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys
from urllib.parse import quote


def inventory(root):
    for name in ("index.html", "sitemap.xml", "ko/index.html", "en/index.html", "ja/index.html"):
        if not (root / name).is_file():
            raise SystemExit(f"Incomplete build: {root / name}")
    return {p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file()}


def compare(path, old, new):
    if old == new:
        return "identical"
    # Only the old one-line head-additions template used CRLF.
    if path.endswith(".html"):
        marker = b'custom.css?v=20260624-content-lightbox">'
        if old.replace(marker + b"\r\n", marker + b"\n") == new:
            return "link-eol"
    if path == "ananke/css/main.css.map":
        a, b = json.loads(old), json.loads(new)
        a.pop("sourceRoot", None)
        b.pop("sourceRoot", None)
        # Without the unused source file, Hugo names the concatenated resource.
        if a.get("sources") == ["themes/ananke/assets/ananke/css/main.css"]:
            if b.get("sources") == ["ananke/css/main.css"]:
                a["sources"] = b["sources"]
        if a == b:
            return "map-paths"
    return "changed"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("baseline", type=Path)
    parser.add_argument("candidate", type=Path)
    args = parser.parse_args()
    if args.baseline.samefile(args.candidate):
        parser.error("Use two distinct publish directories")
    before, after = inventory(args.baseline), inventory(args.candidate)
    counts = Counter()
    for path in sorted(before | after):
        if path in before:
            route = "/" + path
            if route.endswith("/index.html"):
                route = route[:-len("index.html")]
            print("https://blog.plura.io" + quote(route, safe="/:@-_.~+"))
        if path not in after:
            status = "missing"
        elif path not in before:
            status = "added"
        else:
            status = compare(path, (args.baseline / path).read_bytes(),
                             (args.candidate / path).read_bytes())
        counts[status] += 1
        if status in {"missing", "added", "changed"}:
            print(status, path, file=sys.stderr)
    print(dict(counts), file=sys.stderr)
    return int(any(counts[key] for key in ("missing", "added", "changed")))


if __name__ == "__main__":
    sys.exit(main())
