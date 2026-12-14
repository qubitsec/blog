"""Regression tests for the RSS metadata defect and narrowly scoped exceptions."""
import copy
import json
from pathlib import Path
import tempfile
import unittest
from xml.etree import ElementTree as ET

from phase2_policy import (RSS_CORRECTIONS, feed_preservation_errors,
                           feed_validation_errors, rss_corrections)


def tree(rows):
    root = ET.Element('rss')
    channel = ET.SubElement(root, 'channel')
    for row in rows:
        item = ET.SubElement(channel, 'item')
        for key, value in row.items():
            if value is not None:
                ET.SubElement(item, key).text = value
    return ET.ElementTree(root)


HEALTHY = {'title': 'Existing public article', 'pubDate': 'Sun, 13 Dec 2026 09:00:00 +0900',
           'guid': 'https://blog.plura.io/ko/column/existing/',
           'link': 'https://blog.plura.io/ko/column/existing/'}


class RssPolicyTests(unittest.TestCase):
    def test_valid_and_empty_feed(self):
        self.assertFalse(feed_validation_errors(tree([HEALTHY])))
        self.assertFalse(feed_validation_errors(tree([])))

    def test_empty_whitespace_and_missing_title(self):
        for value in ('', '  \t\n', None):
            with self.subTest(title=value):
                row = dict(HEALTHY, title=value)
                self.assertTrue(feed_validation_errors(tree([row])))

    def test_missing_zero_and_sentinel_dates(self):
        for value in (None, '', 'Mon, 01 Jan 0001 00:00:00 +0000',
                      'Sat, 01 Jan 0000 00:00:00 +0000',
                      'Thu, 01 Jan 1970 00:00:00 +0000', 'not a date'):
            with self.subTest(date=value):
                self.assertTrue(feed_validation_errors(tree([dict(HEALTHY, pubDate=value)])))

    def test_duplicate_guid_rejected(self):
        self.assertTrue(feed_validation_errors(tree([HEALTHY, HEALTHY])))

    def test_exact_six_corrections(self):
        rules = rss_corrections()
        before = [HEALTHY] + [rule['before'] for rule in rules]
        after = [HEALTHY] + [rule['after'] for rule in rules if rule['after'] is not None]
        self.assertFalse(feed_preservation_errors(tree(before), tree(after)))
        self.assertFalse(feed_validation_errors(tree(after)))
        self.assertFalse(feed_preservation_errors(tree(after), tree(after)))

    def test_unapproved_healthy_field_changes(self):
        for field, value in [('title', 'Changed healthy title'),
                             ('guid', HEALTHY['guid'] + '?changed=1'),
                             ('link', HEALTHY['link'] + '?changed=1'),
                             ('pubDate', 'Mon, 14 Dec 2026 09:00:00 +0900')]:
            with self.subTest(field=field):
                self.assertTrue(feed_preservation_errors(tree([HEALTHY]),
                                                        tree([dict(HEALTHY, **{field: value})])))

    def test_unapproved_healthy_deletion_and_insertion(self):
        self.assertTrue(feed_preservation_errors(tree([HEALTHY]), tree([])))
        self.assertTrue(feed_preservation_errors(tree([]), tree([HEALTHY])))

    def test_wrong_correction_or_exclusion_rejected(self):
        for rule in rss_corrections():
            wrong = dict(rule['after'] or rule['before'], title='Unreviewed')
            with self.subTest(url=rule['url']):
                self.assertTrue(feed_preservation_errors(tree([rule['before']]), tree([wrong])))

    def test_allowlist_cannot_hide_guid_or_url_changes(self):
        rule = rss_corrections()[0]
        for key in ('guid', 'link'):
            wrong = dict(rule['after'])
            wrong[key] += '?new'
            self.assertTrue(feed_preservation_errors(tree([rule['before']]), tree([wrong])))

    def test_corrected_item_cannot_revert(self):
        rule = rss_corrections()[0]
        self.assertTrue(feed_preservation_errors(tree([rule['after']]), tree([rule['before']])))

    def test_tied_dates_keep_original_policy(self):
        same = dict(HEALTHY, title='Another article',
                    guid=HEALTHY['guid']+'same/', link=HEALTHY['link']+'same/')
        self.assertFalse(feed_preservation_errors(tree([HEALTHY, same]), tree([same, HEALTHY])))
        earlier = dict(same, pubDate='Sat, 12 Dec 2026 09:00:00 +0900')
        self.assertTrue(feed_preservation_errors(tree([HEALTHY, earlier]),
                                                tree([earlier, HEALTHY])))

    def test_allowlist_tampering_rejected(self):
        original = json.loads(RSS_CORRECTIONS.read_text(encoding='utf8'))
        changed = copy.deepcopy(original)
        changed['entries'][0]['after']['pubDate'] = 'Mon, 14 Dec 2026 00:00:00 +0000'
        widened = copy.deepcopy(original)
        widened['entries'].append({'url': HEALTHY['link'], 'action': 'exclude-rss'})
        for payload in (changed, widened):
            with tempfile.TemporaryDirectory() as folder:
                path = Path(folder) / 'changed.json'
                path.write_text(json.dumps(payload), encoding='utf8')
                with self.assertRaises(ValueError):
                    rss_corrections(path)

    def test_term_directory_only_allows_case_variance(self):
        before = tree([dict(HEALTHY, title='Webshell')])
        after = tree([dict(HEALTHY, title='WEBSHELL')])
        for item in (before, after):
            ET.SubElement(item.find('channel'), 'link').text = 'https://blog.plura.io/ko/tags/'
        self.assertFalse(feed_preservation_errors(before, after))
        after.find('channel/item/title').text = 'Different term'
        self.assertTrue(feed_preservation_errors(before, after))
        after.find('channel/item/title').text = 'WEBSHELL'
        before.find('channel/link').text = after.find('channel/link').text = 'https://blog.plura.io/ko/'
        self.assertTrue(feed_preservation_errors(before, after))


if __name__ == '__main__':
    unittest.main(verbosity=2)
