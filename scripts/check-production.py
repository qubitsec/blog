"""Validate the published blog and optionally compare a previous publish tree (Python 3.6+)."""
import argparse
from collections import Counter
import hashlib
from pathlib import Path
import re
import xml.etree.ElementTree as ET

LANGS = ("ko", "en", "ja")
ROOT = Path(__file__).resolve().parents[1]


def require(condition, message):
    if not condition:
        raise SystemExit(message)


def files(tree):
    return {p.relative_to(tree).as_posix() for p in tree.rglob("*") if p.is_file()}


def rss(path):
    return [e.text for e in ET.parse(str(path)).findall("channel/item/link")]


def sitemap(path):
    root = ET.parse(str(path)).getroot()
    return {e.text for e in root.iter("{http://www.sitemaps.org/schemas/sitemap/0.9}loc")}


def digest(path):
    return hashlib.sha256(path.read_bytes()).digest()


def verify(tree, previous=None):
    version = (ROOT / ".hugo-version").read_text().strip()
    names = files(tree)
    require((tree / "index.html").read_bytes() == (ROOT / "static/index.html").read_bytes(),
            "The root was overwritten")
    stats = Counter()
    panels = Counter()
    naver = set()
    for name in sorted(names):
        path = tree / name
        if name.endswith(".xml"):
            ET.parse(str(path))
            stats["xml"] += 1
        if not name.endswith(".html"):
            continue
        text = path.read_text(encoding="utf-8")
        if "wcslog.js" in text:
            require(text.count("wcslog.js") == 1, "Repeated Naver script in " + name)
            naver.add(name)
        if 'class="ananke-nav ' not in text:
            continue
        stats["rendered"] += 1
        lang = name.split("/")[0]
        require('<html lang="' + lang + '"' in text, "Locale: " + name)
        require(text.count('class="ananke-nav-link ') == 6, "Missing menu: " + name)
        require(text.count('rel="canonical"') == 1, "Canonical: " + name)
        for key in ("G-CV7F2BTZ1R", "GTM-MS4HWNDB", "plura-badge.js", "installContentLightbox"):
            require(key in text, key + " missing: " + name)
        if "backdrop-filter: blur(2px)" in text:
            panels[lang] += 1
        stats["mermaid"] += text.count('<pre class="mermaid">')
        stats["tables"] += len(re.findall(r"<table\b", text))
        stats["copy"] += text.count('class="code-copy"')
        if previous and (previous / name).is_file():
            old = (previous / name).read_text(encoding="utf-8")
            if 'class="nested-copy-line-height lh-copy f5"' in old:
                require("backdrop-filter: blur(2px)" in text, "Missing title panel: " + name)
                for tag in ('<pre class="mermaid">', '<table', '<img '):
                    require(text.count(tag) >= old.count(tag), "Missing " + tag + " in " + name)
    require(naver == {"ko/index.html", "ja/index.html"}, "Naver scope: " + repr(naver))
    for lang in LANGS:
        home = (tree / lang / "index.html").read_text(encoding="utf-8")
        require('content="Hugo ' + version + '"' in home, "Unexpected Hugo: " + lang)
        require((tree / lang / "404.html").is_file(), "Missing localized 404")
        require('id="lang-menu"' in home and "ananke-nav-toggle" in home, "Missing navigation")
        require(panels[lang] > 0, "No posts for " + lang)
        require(rss(tree / lang / "index.xml"), "Empty RSS: " + lang)
        sheet = re.search(r'href="(/ananke/css/main[^"]+\.css)"', home)
        require(sheet and sheet[1][1:] in names, "Missing theme CSS: " + lang)
        if previous:
            for file, get in (("sitemap.xml", sitemap), ("index.xml", rss)):
                path = lang + "/" + file
                before, after = get(previous / path), get(tree / path)
                require(before == after, "Review changed links in " + path)
    if previous:
        old = files(previous)
        missing = sorted(p for p in old - names if not p.startswith("ananke/css/"))
        require(not missing, "Missing public files: " + ascii(missing[:10]))
        changed = [p for p in old & names if p.startswith(("images/", "cdn/"))
                   and digest(tree / p) != digest(previous / p)]
        require(not changed, "Changed static files: " + ascii(changed[:10]))
        print("Old/new files:", len(old), len(names), "retired:", ascii(sorted(old - names)[:8]),
              "added:", ascii(sorted(names - old)[:8]))
    print("HTML metrics:", dict(stats), "panels:", dict(panels), "Naver:", sorted(naver))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("publish", type=Path)
    cli.add_argument("--compare", type=Path, help="Previous build of the same content")
    args = cli.parse_args()
    verify(args.publish, args.compare)
