// Run with Node 24 against trusted Hugo output. All index reads stay on disk.
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { resolve, join, sep } from 'node:path';
import { pathToFileURL } from 'node:url';

const cases = JSON.parse(await readFile(new URL('search-cases.json', import.meta.url)));
const site = resolve(process.argv[2] || 'public');
const clients = new Map();

globalThis.fetch = async url => {
  const request = new URL(url, 'https://blog.plura.io');
  const file = resolve(site, '.' + decodeURIComponent(request.pathname));
  assert(file.startsWith(site + sep));
  assert(/^\/(ko|en|ja)\/_search\/[^/]+\.json$/.test(request.pathname));
  return new Response(await readFile(file), { headers: { 'Content-Type': 'application/json' } });
};

async function clientFor(lang) {
  if (!clients.has(lang)) {
    const html = await readFile(join(site, lang, 'search/index.html'), 'utf8');
    const kinds = html.match(/<select id="ux-kind">([\s\S]*?)<\/select>/)?.[1];
    assert(kinds, lang + ' missing document type selector');
    const options = [...kinds.matchAll(/<option value="([^"]*)">([^<]*)<\/option>/g)];
    assert.equal(options[0]?.[1], '', lang + ' missing all types option');
    assert(options.every(([, value, label], i) => label.trim() && (!i || value.trim())),
      lang + ' empty document type');
    assert.equal(new Set(options.map(option => option[1])).size, options.length);
    const src = html.match(/data-client="([^"]+)"/)?.[1];
    assert(src?.startsWith('/' + lang + '/_search/client.') && src.endsWith('.js'));
    const file = resolve(site, '.' + src);
    assert(file.startsWith(site + sep));
    const { createSearch } = await import(pathToFileURL(file));
    clients.set(lang, createSearch());
  }
  return clients.get(lang);
}

for (const [lang, query, path, expected] of cases) {
  const client = await clientFor(lang);
  const { results, total } = await client.search(query, { groupByPage: true, limit: 8 });
  assert.equal(new Set(results.map(group => group.url)).size, results.length);
  if (expected === 'none') {
    assert.equal(total, 0, query);
    continue;
  }
  const target = '/' + lang + '/' + path + '/';
  const index = results.findIndex(group => group.url === target);
  assert(index >= 0 && index < 5, query + ' → ' + target);
  if (!['title', 'exact', 'topic'].includes(expected)) {
    assert(results[index].hits.some(hit => hit.anchor === expected), query);
    const page = await readFile(join(site, target, 'index.html'), 'utf8');
    assert(page.includes('id="' + expected + '"'), expected);
  }
  console.log(lang, query, index + 1);
}

const ko = await clientFor('ko');
const filtered = await ko.search('PQC', {
  groupByPage: true, filters: { topic_keys: 'pqc', content_kind: 'guide' }
});
assert(filtered.results.some(item => item.url === '/ko/column/pqc-letsencrypt-haproxy-two-stage/'));
const ja = await clientFor('ja');
const christmas = '/ja/merry_chrismas/';
const all = await ja.search('メリークリスマス', { groupByPage: true });
assert(all.results.some(item => item.url === christmas), 'Untyped JA page missing from all results');
const columns = await ja.search('メリークリスマス', { groupByPage: true, filters: { content_kind: 'column' } });
assert(!columns.results.some(item => item.url === christmas), 'Untyped JA page in a filtered result');
console.log('Document type options and untyped JA page passed');
console.log(cases.length + ' search cases and combined filters passed');
