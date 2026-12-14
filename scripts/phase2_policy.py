"""Shared preservation rules for PLURA outputs (Python 3.6+)."""
from collections import Counter
import hashlib
import json
from email.utils import parsedate_to_datetime
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
RSS_CORRECTIONS = ROOT / 'data/plura/rss_metadata_corrections.json'
# Changing the one-time exception contract requires an explicit code review too.
RSS_CORRECTIONS_SHA256 = '2311bf093eda0f42e44cd173e13e94c5c8c0da7f9efe3825043ed86283c7d6be'
RSS_FIELDS = ('title', 'pubDate', 'guid', 'link')


def tool_paths(lang):
    paths = {lang + '/' + section + '/' for section in
             ('glossary', 'subscribe', 'updates', 'checklists')}
    if lang == 'ko':
        paths.update('ko/checklists/' + name + '/' for name in
                     ('pqc-transition', 'waf-deployment', 'xdr-evaluation'))
    return paths


def rss_corrections(path=None):
    """Load the reviewed six-item contract; never accept a widened exception file."""
    raw = (Path(path) if path is not None else RSS_CORRECTIONS).read_bytes()
    if hashlib.sha256(raw).hexdigest() != RSS_CORRECTIONS_SHA256:
        raise ValueError('RSS correction allowlist changed; review exact fields and checksum')
    data = json.loads(raw.decode('utf8'))
    return data['entries']


def feed_rows(channel):
    return [{key: item.findtext(key) for key in RSS_FIELDS}
            for item in channel.findall('channel/item')]


def _signature(rows, fold_term_titles=False):
    # Preserve exact date sequence and identity multiset at each instant.
    # Hugo may change the order of entries tied at the same publication instant.
    values = [(row['pubDate'], row['guid'], row['link'],
               (row['title'] or '').casefold() if fold_term_titles else row['title'])
              for row in rows]
    return [row[0] for row in values], sorted(values, key=repr)


def feed_signature(channel):
    return _signature(feed_rows(channel))


def feed_validation_errors(channel):
    """Reject empty titles, missing/zero dates, invalid dates and duplicate GUIDs."""
    errors = []
    rows = feed_rows(channel)
    for value, count in Counter(row['guid'] for row in rows).items():
        if count > 1:
            errors.append('Duplicate RSS GUID: ' + repr(value))
    for row in rows:
        label = row['link'] or row['guid'] or '(unidentified item)'
        if not (row['title'] or '').strip():
            errors.append('Empty RSS title: ' + label)
        if not row['guid'] or not row['link']:
            errors.append('Missing RSS GUID/link: ' + label)
        raw = (row['pubDate'] or '').strip()
        # The email parser can reinterpret 0000 as 2000; inspect the raw year too.
        match = re.match(r'^(?:[A-Za-z]{3},\s*)?\d{1,2}\s+[A-Za-z]{3}\s+(\d{4})\s+', raw)
        try:
            date = parsedate_to_datetime(raw)
            valid = (match is not None and int(match.group(1)) > 1 and
                     date.year > 1 and date.tzinfo is not None)
            # A Unix epoch placeholder is also not an established publication date.
            epoch = (date.year, date.month, date.day, date.hour, date.minute, date.second)
            valid = valid and epoch != (1970, 1, 1, 0, 0, 0)
        except (TypeError, ValueError, OverflowError):
            valid = False
        if not valid:
            errors.append('Missing, zero/sentinel or invalid RSS publication date: ' + label)
    return errors


def feed_preservation_errors(before, after):
    """Apply exact reviewed corrections, then compare every unaffected field/order.

    Already-corrected baselines are also accepted, but may not regress to the old
    zero-date state. No baseline is rewritten and unrelated items are never ignored.
    """
    rules = rss_corrections()
    old, new = feed_rows(before), feed_rows(after)
    errors = []
    for label, rows in (('before', old), ('after', new)):
        duplicates = [value for value, count in Counter(row['guid'] for row in rows).items()
                      if count > 1]
        if duplicates:
            errors.append('Duplicate RSS GUID in ' + label + ': ' + repr(duplicates))
    ignored = set()
    for rule in rules:
        url = rule['url']
        old_hits = [row for row in old if row['guid'] == url or row['link'] == url]
        new_hits = [row for row in new if row['guid'] == url or row['link'] == url]
        if not old_hits and not new_hits:
            continue
        if len(old_hits) != 1:
            errors.append('Unapproved RSS item insertion or duplicate: ' + url)
            continue
        if rule['action'] == 'exclude-rss':
            if old_hits[0] != rule['before'] or new_hits:
                errors.append('RSS exclusion differs from exact reviewed values: ' + url)
            else:
                ignored.add(url)
        elif old_hits[0] == rule['before']:
            if new_hits != [rule['after']]:
                errors.append('RSS correction differs from exact reviewed values: ' + url)
            else:
                # Only this approved metadata correction may move in date order.
                ignored.add(url)
        elif old_hits[0] != rule['after'] or new_hits != [rule['after']]:
            errors.append('Corrected RSS metadata changed or reverted: ' + url)
    old_kept = [row for row in old if row['guid'] not in ignored]
    new_kept = [row for row in new if row['guid'] not in ignored]
    channel_url = before.findtext('channel/link') or ''
    term_directory = (channel_url == after.findtext('channel/link') and
                      re.fullmatch(r'https://blog\.plura\.io/(ko|en|ja)/(tags|categories)/',
                                   channel_url) is not None)
    # A taxonomy-directory item is a term, not an article. Hugo may choose the
    # case spelling of the same term differently across otherwise identical builds.
    # Preserve its GUID/link/date/order exactly and permit case-only label variance.
    if _signature(old_kept, term_directory) != _signature(new_kept, term_directory):
        errors.append('Unauthorised RSS title/GUID/link/date/order change')
    return errors
