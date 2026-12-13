const root = document.querySelector('.ux-search');
const find = selector => root.querySelector(selector);
const { labels, posts } = JSON.parse(find('#ux-data').textContent);
const form = find('form');
const input = form.elements.q;
const topic = find('#ux-topic');
const kind = find('#ux-kind');
const locale = find('#ux-locale');
const state = find('#ux-state');
const results = find('#ux-results');
const more = find('#ux-more');
const retry = find('#ux-retry');
const examples = find('#ux-examples');
const fallback = find('#ux-fallback');
const batch = 8;
let client, revision = 0, composing = false;

function element(tag, text) {
  const node = document.createElement(tag);
  node.textContent = text;
  return node;
}

function render(group) {
  const meta = posts[group.url];
  if (!meta) throw Error('Stale search index');
  const li = document.createElement('li');
  const story = element('a', meta.title);
  story.href = group.url;
  const title = document.createElement('h2');
  title.append(story);
  const byline = [meta.kind, meta.review && labels.reviewed + ' ' + meta.review].filter(Boolean);
  if (byline.length) li.append(element('small', byline.join(' · ')));
  li.append(title);
  const summary = meta.description || group.hits.find(hit => !hit.anchor)?.snippet || group.hits[0].snippet;
  if (summary) li.append(element('p', summary));
  const anchors = new Set();
  const links = document.createElement('ul');
  for (const hit of group.hits) {
    if (!hit.anchor || anchors.has(hit.anchor)) continue;
    anchors.add(hit.anchor);
    const link = element('a', hit.title);
    link.href = group.url + '#' + encodeURIComponent(hit.anchor);
    const item = document.createElement('li');
    item.append(link);
    links.append(item);
  }
  if (links.childElementCount > 4) {
    const details = document.createElement('details');
    details.append(element('summary', labels.uxMatches + ' (' + links.childElementCount + ')'), links);
    li.append(details);
  } else if (links.childElementCount) li.append(links);
  return li;
}

function params() {
  const values = new URLSearchParams();
  if (input.value.trim()) values.set('q', input.value.trim());
  if (topic.value) values.set('topic', topic.value);
  if (kind.value) values.set('kind', kind.value);
  return values;
}

async function search(append = false) {
  const id = ++revision;
  const query = input.value.trim();
  if (!append) results.replaceChildren();
  const offset = results.childElementCount;
  more.hidden = retry.hidden = true;
  examples.hidden = fallback.hidden = Boolean(query);
  state.textContent = query ? labels.searching : '';
  if (!query) return;
  try {
    const filters = {};
    if (topic.value) filters.topic_keys = topic.value;
    if (kind.value) filters.content_kind = kind.value;
    const module = await import(root.dataset.client);
    if (id !== revision) return;
    client ??= module.createSearch();
    const page = await client.search(query, { filters, limit: batch, offset, groupByPage: true });
    if (id !== revision) return;
    const items = page.results.map(render);
    results.append(...items);
    state.textContent = page.total ? labels.resultCount.replace('{n}', page.total) : labels.emptyResults;
    more.hidden = results.childElementCount >= page.total;
    fallback.hidden = page.total > 0;
    if (append && items.length) items[0].querySelector('a').focus();
  } catch {
    if (id !== revision) return;
    client = null;
    state.textContent = labels.searchError;
    retry.hidden = fallback.hidden = false;
  }
}

function submit() {
  if (composing) return;
  const url = new URL(location.href);
  url.search = params();
  if (url.href !== location.href) history.pushState(null, '', url);
  search();
}

function restore() {
  const p = new URLSearchParams(location.search);
  input.value = (p.get('q') || '').slice(0, input.maxLength);
  for (const [key, select] of [['topic', topic], ['kind', kind]]) {
    select.value = p.get(key) || '';
    if (select.selectedIndex < 0) select.selectedIndex = 0;
  }
  search();
}

form.addEventListener('submit', e => { e.preventDefault(); submit(); });
input.addEventListener('compositionstart', () => { composing = true; });
input.addEventListener('compositionend', () => { composing = false; });
for (const select of [topic, kind]) select.addEventListener('change', submit);
locale.addEventListener('change', () => {
  const next = new URL(locale.value, location.origin);
  if (input.value.trim()) next.searchParams.set('q', input.value.trim());
  location.assign(next);
});
more.addEventListener('click', () => search(true));
retry.addEventListener('click', () => location.reload());
window.addEventListener('popstate', restore);
restore();
