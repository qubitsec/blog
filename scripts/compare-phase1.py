"""Offline regression checks for two full builds from the same article set."""
import csv
from phase2_policy import feed_preservation_errors, feed_signature, tool_paths
import hashlib
import html
import json
from pathlib import Path
import re
import sys
from urllib.parse import unquote, urlsplit
import xml.etree.ElementTree as ET


before, after, output = map(Path, sys.argv[1:])
issues = []
totals = {}


def check(ok, msg):
    if not ok:
        issues.append(msg)


def inventory(folder):
    return {f.relative_to(folder).as_posix() for f in folder.rglob('*') if f.is_file()}


def read(folder, rel):
    return (folder / rel).read_text(encoding='utf8')


def meta(text):
    return re.findall(r'<link rel="canonical" href="([^"]+)"', text)


def images(text):
    return sorted(re.findall(r'<img\b[^>]*?src="([^"]+)"', text))


def diagram_sources(text):
    # Earlier builds kept the source directly in the rendering target.
    if '<pre class="ux-mermaid-source"' in text:
        pattern = r'<pre class="ux-mermaid-source"[^>]*><code>(.*?)</code></pre>'
    else:
        pattern = r'<pre class="mermaid">(.*?)</pre>'
    return [html.unescape(value) for value in re.findall(pattern, text, re.S)]


def ids(text):
    return set(re.findall(r'<h[1-6]\b[^>]*\bid="([^"]+)"', text))


def anchors(text):
    return [unquote(html.unescape(path)) for path in re.findall(r'href="#([^"]+)"', text)]


def xml_info(folder, rel):
    xml = ET.parse(str(folder / rel))
    return (feed_signature(xml),
            {e.text for e in xml.iter() if e.tag.endswith('}loc')},
            {(e.attrib.get('hreflang'), e.attrib.get('href')) for e in xml.iter()
             if 'hreflang' in e.attrib})


def digest(file):
    return hashlib.sha256(file.read_bytes()).hexdigest()


old, new = inventory(before), inventory(after)
langs = ('ko', 'en', 'ja')
posts = set()
for lang in langs:
    index = json.loads(read(after, lang + '/_search/meta.json'))
    indexed = {unquote(row[0]).strip('/') + '/index.html' for row in index['pages']}
    check(len(indexed) == len(index['pages']), lang + ' duplicate pages')
    tools = {p+'index.html' for p in tool_paths(lang) if '/glossary/' in p or '/checklists/' in p and p.count('/') == 3}
    check(tools <= indexed, lang+' missing indexed tools')
    check(all(k in old and k.startswith(lang + '/') for k in indexed-tools), lang + ' index scope')
    check(all(not re.match(r'^\w+/(search|categories|tags)/', k) for k in indexed), lang + ' type')
    posts.update(indexed-tools)
    search = read(after, lang + '/search/index.html')
    for key in ['GTM-MS4HWNDB', 'G-CV7F2BTZ1R', 'wcslog.js', 'plura-badge.js']:
        check(key not in search, lang + ' search privacy ' + key)
    _, urls, alt = xml_info(after, lang + '/sitemap.xml')
    totals[lang] = {'indexed': len(indexed), 'sitemap': len(urls), 'alternate': len(alt)}
    home = lang + '/index.html'
    x = re.findall(r'<a href="([^"]+)" class="link black dim">', read(before, home))
    if not x:
        x = re.findall(r'<h3><a href="([^"]+)">', read(before, home))
    y = re.findall(r'<h3><a href="([^"]+)">', read(after, home))
    if x != y:
        dates = {urlsplit(e.findtext('link')).path: e.findtext('pubDate') for e in
                 ET.parse(str(before / lang / 'index.xml')).findall('channel/item')}
        check(sorted(x) == sorted(y) and all(a == b or (dates.get(a) and dates[a] == dates.get(b))
                                            for a, b in zip(x, y)), 'latest ' + lang)
    check(bool(x), 'empty latest ' + lang)
    totals[lang]['latest'] = len(y)

removed = sorted(p for p in old-new if not p.startswith(('css/phase1.', 'js/plura/', 'ananke/css/'))
                 and '/_search/' not in p)
check(not removed, 'removed ' + str(removed[:8]))
rendered = set()
found = set()
keys = ['mermaid', 'tables', 'copy', 'cards', 'code', 'articles', 'toc', 'images',
        'html', 'xml', 'canonicals', 'meta', 'anchors', 'static', 'hubs', 'links']
totals.update(dict.fromkeys(keys, 0))
toc_missing = []
with output.open('w', newline='', encoding='utf-8-sig') as stream:
    rows = csv.writer(stream)
    rows.writerow(['path', 'before', 'after', 'changes to review'])
    for p in sorted(old | new):
        count = len(issues)
        if p in old and p in new:
            if p.endswith('.xml'):
                x, y = xml_info(before, p), xml_info(after, p)
                if p in (l+'/sitemap.xml' for l in langs):
                    permitted = {'https://blog.plura.io/'+path for path in tool_paths(p.split('/')[0])}
                    extra = {(lang,'https://blog.plura.io/'+path) for lang in langs
                             for path in tool_paths(lang) if path.count('/') == 2}
                    check(x[1] | permitted == y[1] and x[2] | extra == y[2], 'sitemap: '+p)
                else:
                    rss_errors = feed_preservation_errors(ET.parse(str(before / p)),
                                                          ET.parse(str(after / p)))
                    check(x[1:] == y[1:] and not rss_errors,
                          'RSS or sitemap: ' + p + ' ' + repr(rss_errors))
                totals['xml'] += 1
            elif p.endswith('.html'):
                a, b = read(before, p), read(after, p)
                totals['html'] += 1
                check(meta(a) == meta(b), 'canonical: ' + p)
                totals['canonicals'] += len(meta(b))
                if 'data-article' in b:
                    rendered.add(p)
                    totals['articles'] += 1
                    x = a.partition('<main')[2].partition('</main>')[0]
                    y = b.partition('<main')[2].partition('</main>')[0]
                    check('class="ux-heading"' in y, 'heading: ' + p)
                    body = y.partition('class="ux-body nested-copy-line-height"')[2].split('>', 1)[1]
                    check(images(x) == images(body), 'img src: ' + p)
                    totals['images'] += len(images(body))
                    sources = diagram_sources(y)
                    totals['mermaid'] += len(sources)
                    check(diagram_sources(x) == sources and len(sources) == y.count('<pre class="mermaid">'),
                          'mermaid: ' + p)
                    for key, regex in [('code', r'<pre(?! class="ux-mermaid-source")[^>]*><code\b.*?</code></pre>'),
                                       ('copy', r'class="code-copy"'), ('tables', r'<table\b')]:
                        original = re.findall(regex, x, re.S)
                        result = re.findall(regex, y, re.S)
                        totals[key] += len(result)
                        check(original == result, key + ': ' + p)
                    check(ids(x) <= ids(y), 'lost anchor: ' + p)
                    totals['anchors'] += len(ids(x))
                    all_ids = set(re.findall(r' id="([^"]+)"', y))
                    toc = y.partition('id="TableOfContents"')[2].partition('</nav>')[0]
                    if toc:
                        totals['toc'] += 1
                        for ref in anchors(toc):
                            if ref not in all_ids:
                                toc_missing.append((p, ref))
                    totals['meta'] += y.count('class="ux-meta"')
                    totals['cards'] += y.count('class="ux-file"')
                if 'class="ux-guide"' in b:
                    totals['hubs'] += 1
                    check(re.findall('href="([^"]+)" class="link black dim"', a) ==
                          re.findall('href="([^"]+)" class="link black dim"', b), 'tag list: ' + p)
                    for link in re.findall('<h3><a href="([^"]+)">', b):
                        item = urlsplit(link)
                        rel = unquote(item.path.strip('/')) + '/index.html'
                        check(rel in posts and (not item.fragment or
                              unquote(item.fragment) in ids(read(after, rel))), 'hub: ' + link)
                        totals['links'] += 1
                if 'ananke-nav ' in b:
                    check(b.count('class="ananke-nav-link ') == 6, 'menu: ' + p)
                    check('class="ux-find"' in b, 'search nav: ' + p)
                    for loc, url in re.findall('hreflang="([^"]+)"[^>]*?href="([^"]+)"', b):
                        dest = unquote(urlsplit(url).path).strip('/')
                        if not dest.endswith('.html'):
                            dest += '/index.html'
                        if dest not in new:
                            found.add(dest)
            elif p.startswith(('images/', 'cdn/')) or '/howto-artex-llm/' in p:
                check(digest(before / p) == digest(after / p), 'static: ' + p)
                totals['static'] += 1
        rows.writerow([p, int(p in old), int(p in new), ' | '.join(issues[count:])])
check(not toc_missing, 'toc: ' + repr(toc_missing[:6]))
check(not found, 'switch links: ' + repr(sorted(found)[:8]))
check(rendered == posts, 'index page difference: ' + repr(sorted(rendered ^ posts)[:8]))
check(totals['cards'] == 7, 'expected six ARTEX downloads and the Java4Shell ZIP')
totals.update(before=len(old), after=len(new), removed=len(removed), issues=len(issues))
output.with_suffix('.json').write_text(json.dumps({'totals': totals, 'issues': issues},
                                       ensure_ascii=False, indent=2), encoding='utf8')
print(totals)
if issues:
    print(issues[:12])
    sys.exit(1)
