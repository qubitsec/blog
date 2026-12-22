"""Validate the published blog and optionally compare a previous publish tree (Python 3.6+)."""
import argparse
from phase2_policy import feed_preservation_errors, feed_signature, tool_paths
from collections import Counter
import hashlib
from pathlib import Path
import re
from urllib.parse import unquote, urlsplit
import xml.etree.ElementTree as ET

LANGS = ("ko", "en", "ja")
ROOT = Path(__file__).resolve().parents[1]


def require(condition, message):
    if not condition:
        raise SystemExit(message)


def files(tree):
    return {p.relative_to(tree).as_posix() for p in tree.rglob("*") if p.is_file()}


def rss(path):
    return feed_signature(ET.parse(str(path)))


def sitemap(path):
    root = ET.parse(str(path)).getroot()
    return {e.text for e in root.iter("{http://www.sitemaps.org/schemas/sitemap/0.9}loc")}


def digest(path):
    return hashlib.sha256(path.read_bytes()).digest()


def topic_target(href):
    path = unquote(urlsplit(href).path).lstrip("/")
    return path + "index.html" if path.endswith("/") else path


def verify_topics(home, lang, names, guides, articles):
    tags = "/{}/tags/".format(lang)
    require('href="{}"'.format(tags) in home and topic_target(tags) in names,
            "Missing tag index: " + tags)
    cards = re.findall(r'<a class="ux-topic [^"]+" href="([^"]+)"[^>]*>(.*?)</a>', home, re.S)
    require(cards, "Missing topic cards: " + lang)
    slider = re.findall(r'<script src="(/js/plura/topic-slider\.[a-f0-9]+\.js)"', home)
    controls = re.findall(r'<button [^>]*aria-controls="topic-cards"[^>]*>', home)
    if len(cards) > 4:
        require(len(slider) == 1 and slider[0][1:] in names, "Missing topic slider: " + lang)
        require(len(controls) == 2 and all('aria-label=""' not in b and 'aria-label="' in b for b in controls),
                "Missing topic navigation labels: " + lang)
    else:
        require(not slider and not controls, "Unexpected topic navigation: " + lang)
    for href, card in cards:
        links = guides.get(topic_target(href))
        require(links, "Missing or empty topic guide: " + href)
        posts = {topic_target(link) for link in links}
        for post in posts:
            require(post in articles, "Unpublished topic article: {} in {}".format(post, href))
        count = re.search(r'class="ux-topic-count">[^<]*?(\d+)', card)
        require(count and int(count[1]) == len(posts), "Wrong topic count: " + href)
        require(card.count("<li>") == len(links), "Wrong topic step count: " + href)


def verify(tree, previous=None):
    version = (ROOT / ".hugo-version").read_text().strip()
    names = files(tree)
    require((tree / "index.html").read_bytes() == (ROOT / "static/index.html").read_bytes(),
            "The root was overwritten")
    require("favicon.ico" in names and (tree / "favicon.ico").read_bytes().startswith(b"\x00\x00\x01\x00"),
            "Missing or invalid ICO favicon")
    stats = Counter()
    articles = Counter()
    article_paths = set()
    guides = {}
    naver = set()
    for name in sorted(names):
        path = tree / name
        if name.endswith(".xml"):
            ET.parse(str(path))
            stats["xml"] += 1
        if not name.endswith(".html"):
            continue
        text = path.read_text(encoding="utf-8")
        if name == "index.html" or 'class="ananke-nav ' in text:
            head = text.partition("</head>")[0]
            icons = re.findall(r'<link\b[^>]*\brel="(?:shortcut )?icon"[^>]*>', head)
            require(len(icons) == 1 and 'href="/favicon.ico"' in icons[0], "Favicon: " + name)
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
        tracking = ("G-CV7F2BTZ1R", "GTM-MS4HWNDB", "plura-badge.js")
        if name in {p + "index.html" for p in tool_paths(lang) | {lang + "/reading-list/"}}:
            require(not any(key in text for key in tracking + ("wcslog.js",)), "Tracking on " + name)
            require("p2-shell" in text, "Missing tool shell: " + name)
            if "/reading-list/" in name:
                require("noindex" in text, "Reading list must not be indexed")
            continue
        if name == lang + "/search/index.html":
            require(not any(key in text for key in tracking), "Third-party script on search")
            require("data-client=" in text and "ux-results" in text, "Missing search client")
            continue
        for key in tracking + ("installContentLightbox",):
            require(key in text, key + " missing: " + name)
        if '<section class="ux-guide">' in text:
            guide = text.partition('<section class="ux-guide">')[2].partition("</section>")[0]
            guides[name] = re.findall(r'<h3><a href="([^"]+)">', guide)
        if "data-article" in text:
            article_paths.add(name)
            articles[lang] += 1
            require('class="ux-heading"' in text, "Missing article heading: " + name)
            for size, url, digest_hex in re.findall(
                r'class="ux-file" data-size="(\d+)".*?download="[^"]+" href="(/[^"]+)".*?<code>([a-f0-9]{64})</code>',
                text, re.S
            ):
                target = tree / url.lstrip("/")
                require(url.lstrip("/") in names and target.stat().st_size == int(size)
                        and digest(target).hex() == digest_hex, "Invalid resource: " + url)
                stats["resources"] += 1
            stats["cards"] += text.count('class="ux-file"')
        diagrams = text.count('<pre class="mermaid">')
        if diagrams:
            require(diagrams == text.count('<div class="ux-mermaid">')
                    == text.count('<pre class="ux-mermaid-source"')
                    == text.count('class="ux-mermaid-toggle"')
                    == text.count('class="ux-mermaid-copy"'), "Incomplete Mermaid UI: " + name)
            module = re.search(r'import\("(/js/plura/mermaid\.[a-f0-9]+\.js)"\)', text)
            require(module and module[1][1:] in names, "Missing Mermaid module: " + name)
        stats["mermaid"] += diagrams
        stats["tables"] += len(re.findall(r"<table\b", text))
        stats["copy"] += text.count('class="code-copy"')
        if previous and (previous / name).is_file():
            old = (previous / name).read_text(encoding="utf-8")
            if 'backdrop-filter: blur(2px)' in old or 'data-article' in old:
                require("data-article" in text, "Missing article: " + name)
                for tag in ('<pre class="mermaid">', '<table', '<img '):
                    require(text.count(tag) >= old.count(tag), "Missing " + tag + " in " + name)
    require(stats["cards"] == stats["resources"], "Incomplete file card")
    require(naver == {"ko/index.html", "ja/index.html"}, "Naver scope: " + repr(naver))
    for lang in LANGS:
        home = (tree / lang / "index.html").read_text(encoding="utf-8")
        verify_topics(home, lang, names, guides, article_paths)
        require('content="Hugo ' + version + '"' in home, "Unexpected Hugo: " + lang)
        require((tree / lang / "404.html").is_file(), "Missing localized 404")
        require('id="lang-menu"' in home and "ananke-nav-toggle" in home, "Missing navigation")
        require(lang + "/search/index.html" in names and lang + "/_search/meta.json" in names,
                "Missing search assets: " + lang)
        require(articles[lang] > 0, "No posts for " + lang)
        require(rss(tree / lang / "index.xml")[0], "Empty RSS: " + lang)
        sheet = re.search(r'href="(/ananke/css/main[^"]+\.css)"', home)
        require(sheet and sheet[1][1:] in names, "Missing theme CSS: " + lang)
        if previous:
            for file, get in (("sitemap.xml", sitemap), ("index.xml", rss)):
                path = lang + "/" + file
                before, after = get(previous / path), get(tree / path)
                if file == "sitemap.xml":
                    before |= {"https://blog.plura.io/" + p for p in tool_paths(lang)}
                    require(before == after, "Review changed links in " + path)
                else:
                    errors = feed_preservation_errors(ET.parse(str(previous / path)),
                                                      ET.parse(str(tree / path)))
                    require(not errors, "Review changed RSS in " + path + ": " + repr(errors))
    if previous:
        old = files(previous)
        missing = sorted(p for p in old - names if not p.startswith(("ananke/css/", "js/plura/", "css/phase1.", "ko/_search/", "ja/_search/", "en/_search/")))
        require(not missing, "Missing public files: " + ascii(missing[:10]))
        changed = [p for p in old & names if p.startswith(("images/", "cdn/"))
                   and digest(tree / p) != digest(previous / p)]
        require(not changed, "Changed static files: " + ascii(changed[:10]))
        print("Old/new files:", len(old), len(names), "retired:", ascii(sorted(old - names)[:8]),
              "added:", ascii(sorted(names - old)[:8]))
    print("HTML metrics:", dict(stats), "articles:", dict(articles), "Naver:", sorted(naver))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("publish", type=Path)
    cli.add_argument("--compare", type=Path, help="Previous build of the same content")
    args = cli.parse_args()
    verify(args.publish, args.compare)
