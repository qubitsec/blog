"""Check PLURA tools, search corpus and feeds in a production output (Python 3.6+)."""
import json
import re
import sys
from email.utils import parsedate_to_datetime
from pathlib import Path
from urllib.parse import unquote, urlsplit
from xml.etree import ElementTree as ET

from phase2_policy import feed_signature, tool_paths

ROOT = Path(__file__).resolve().parents[1]
DEST = Path(sys.argv[1])
BEFORE = Path(sys.argv[2]) if len(sys.argv) > 2 else None
ORIGIN = 'https://blog.plura.io'
LANGS = ('ko', 'ja', 'en')


def check(value, message):
    if not value:
        raise SystemExit(message)


def load(name):
    return json.loads((ROOT / 'data/plura' / (name+'.json')).read_text(encoding='utf8'))


def read(rel):
    return (DEST / rel).read_text(encoding='utf8')


def file(url):
    parts = urlsplit(url)
    check(not parts.netloc or 'https://'+parts.netloc == ORIGIN, 'External: '+url)
    path = unquote(parts.path).lstrip('/')
    check('..' not in path.split('/'), 'Path: '+url)
    return path + ('index.html' if path.endswith('/') else '')


def items(path):
    root = ET.parse(str(path))
    return [(i.findtext('guid'), i.findtext('link'), i.findtext('pubDate'))
            for i in root.findall('channel/item')]


terms = load('glossary')
ids = {term['id'] for term in terms}
check(len(ids) == len(terms) and len(ids) >= 12, 'Glossary IDs')
for term in terms:
    check(term['full'] and term['source'].startswith('https://') and
          all(term['definition'][lang].strip() for lang in LANGS), term['id'])

lists = load('checklists')
check(len(lists) == len({row['id'] for row in lists}) == 3, 'Checklist IDs')
for row in lists:
    slug = 'ko/checklists/'+row['id']+'/'
    page = read(slug+'index.html')
    keys = {i['id'] for i in row['items']}
    check(len(keys) == len(row['items']) == page.count('class="p2-item"') == 10, slug)
    check(row['version'] >= 1, slug)
    for i in row['items']:
        check(i['version'] >= 1 and i['how'] and i['done'] and i['title'] and
              'data-key="'+i['id']+'"' in page, i['id'])
    links = re.findall(r'href="(/ko/[^"]+#[^"]+)"', page.partition('class="p2-items"')[2])
    check(len(links) == 10, 'Evidence: '+slug)
    for link in links:
        check('id="'+unquote(urlsplit(link).fragment)+'"' in read(file(link)), link)

manifest = None
events = [e for e in load('content_updates') if e['public'] is True]
for lang in LANGS:
    base = lang+'/'
    paths = tool_paths(lang)
    for path in paths | {base+'reading-list/'}:
        page = read(path+'index.html')
        check('rel="canonical" href="'+ORIGIN+'/'+path+'"' in page, path)
        check(not re.search(r'<script[^>]+src="(?:https?:)?//', page), 'Remote script '+path)
        check(not any(x in page for x in ['GTM-', 'wcslog.js', 'plura-badge.js','p2-fixture-']), path)
        for attr in ('script[^>]+src', 'link rel="stylesheet" href'):
            assets = re.findall('<'+attr+'="([^"]+)"', page)
            check(len(assets) == len(set(assets)), 'Repeated asset: '+path)
            for url in assets:
                check((DEST / file(url)).is_file(), url)
    glossary = read(base+'glossary/index.html')
    check(set(re.findall('<h2 id="([^"]+)"', glossary)) == ids, 'Glossary '+lang)
    listing = read(base+'checklists/index.html')
    check(listing.count('class="p2-tile"') == 3 and listing.count('hreflang="ko"') >= 3, lang)
    library = read(base+'reading-list/index.html')
    data = re.search(r'data-index="([^"]+)"', library).group(1)
    check(manifest in (None,data), 'Inconsistent article manifest')
    manifest = data
    articles = json.loads(read(file(data)))
    article_paths = {file(post['path']) for post in articles if post['lang'] == lang}
    check(len(article_paths) == sum(p['lang'] == lang for p in articles), 'Duplicate articles')
    expected = article_paths | {p+'index.html' for p in paths if '/glossary/' in p or p.count('/') == 3}
    index = json.loads(read(base+'_search/meta.json'))
    search = read(base+'search/index.html')
    ui = json.loads(re.search(r'id="ux-data"[^>]*>(.*?)</script>', search, re.S).group(1))['posts']
    indexed = {file(row[0]) for row in index['pages']}
    check(expected == indexed == {file(url) for url in ui}, 'Search mismatch '+lang+repr(expected ^ indexed)[:180])
    check(len(expected) == len(ui) == len(index['pages']), 'Search duplicates')
    links = re.findall(r'href="([^"]+)" class="p2-address"', read(base+'subscribe/index.html'))
    topics = load('topics')[lang]
    expected_feeds = {base+'index.xml', base+'updates/index.xml'}
    expected_feeds.update(t.get('source',lang)+'/tags/'+t['tag']+'/index.xml' for t in topics)
    check(len(links) == len(topics)+2 == len(expected_feeds) and
          {file(link) for link in links} == expected_feeds, 'Subscriptions: '+lang)
    for link in links:
        feed = file(link)
        check(link.startswith(ORIGIN+'/') and feed.endswith('/index.xml'), link)
        channel = ET.parse(str(DEST / feed)).find('channel')
        check(unquote(channel.findtext('link')).rstrip('/') == unquote(link).rsplit('/',1)[0], link)
        check(channel.findtext('language').startswith(feed.split('/')[0]), link)
        rows = items(DEST / feed)
        check(len(rows) == len({r[0] for r in rows}), 'GUID '+link)
        for guid, url, date in rows:
            check(guid and url.startswith(ORIGIN+'/') and (DEST / file(url)).is_file(), url)
            check(parsedate_to_datetime(date), url)
        if feed == base+'updates/index.xml':
            check({r[0] for r in rows} == {e['event_id'] for e in events}, link)
            check(all(g.get('isPermaLink') == 'false' for g in channel.findall('item/guid')), link)
    print(lang, 'articles', len(article_paths), 'search', len(indexed), 'feeds', len(links))

if BEFORE:
    count = 0
    for path in BEFORE.rglob('index.xml'):
        rel = path.relative_to(BEFORE)
        if 'updates' in rel.parts:
            continue
        check(feed_signature(ET.parse(str(path))) == feed_signature(ET.parse(str(DEST / rel))),
              'RSS identity '+str(rel))
        count += 1
    print('RSS GUID / link / date', count)
    for rel in ['ko/column/pqc-letsencrypt-haproxy-two-stage', 'ko/tech/checklist-xdr',
                'ko/column/waf_ips_utm_comparison', 'en/column/ips_ndr_needed',
                'ja/column/agent_based_security_shift']:
        rel += '/index.html'
        old = (BEFORE / rel).read_text(encoding='utf8')
        new = read(rel)
        check('class="p2-term"' in new, 'Term: '+rel)
        for pattern in [r'<pre\b.*?</pre>', r'<h[1-6]\b[^>]*\bid="([^"]+)"', r'href="([^"]+\.zip)"']:
            check(re.findall(pattern, old, re.S) == re.findall(pattern, new, re.S), 'Integrity '+rel)
print('Phase 2 OK')
