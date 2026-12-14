def tool_paths(lang):
    paths = {lang + '/' + section + '/' for section in
             ('glossary', 'subscribe', 'updates', 'checklists')}
    if lang == 'ko':
        paths.update('ko/checklists/' + name + '/' for name in
                     ('pqc-transition', 'waf-deployment', 'xdr-evaluation'))
    return paths


def feed_signature(channel):
    # Hugo may emit a different order for posts tied at the same instant.
    # Preserve the exact date sequence and the full identity multiset at each instant.
    rows = [(p.findtext('pubDate'), p.findtext('guid'), p.findtext('link'))
            for p in channel.findall('channel/item')]
    return [r[0] for r in rows], sorted(rows, key=repr)
