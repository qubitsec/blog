export const $ = selector => document.querySelector(selector);
export const labels = JSON.parse($('#p2-labels').textContent);
export function node(tag, text, cls) {
  const el = document.createElement(tag);
  if (text) el.textContent = text;
  if (cls) el.className = cls;
  return el;
}

const prefix = 'plura.blog.phase2.';
const product = 'plura.blog';
const version = 1;
const limit = 2 * 1024 * 1024;
export const states = {
  unreviewed:'미확인', confirmed:'확인 완료', action_required:'보완 필요', not_applicable:'해당 없음'
};
const versionNumber = n => Number.isSafeInteger(n) && n >= 1;
const timestamp = s => typeof s === 'string' && s.length === 24 && new Date(s).toISOString() === s;
const fields = (o, keys) => o && typeof o === 'object' && !Array.isArray(o) &&
  Object.keys(o).length === keys.length && keys.every(k => Object.prototype.hasOwnProperty.call(o,k));
function check(test, message = labels.Invalid) {
  if (!test) throw new Error(message);
}
export function pathFor(path, lang) {
  try {
    const decoded = decodeURIComponent(path).normalize('NFC');
    if (!decoded.startsWith('/'+lang+'/') || decoded.length > 1024 ||
        /[\\?#%\u0000-\u001f\u007f<>":]|\/\/|\/\.{1,2}(?:\/|$)/.test(decoded)) return '';
    return decoded.endsWith('/') ? decoded : decoded+'/';
  } catch { return ''; }
}
export const identity = r => r.lang ? r.id : r.id+'@'+r.version;

export function recordStore(list, versionId, paint) {
  const kind = list ? 'checklists' : 'readingList';
  const key = prefix + kind + '.v1' + (list ? '.'+list : '');
  const marker = prefix+'migration';
  const envelope = rows => ({
    product, kind, schema:version, ...(list ? {list,definition:versionId} : {}), items:[...rows.values()]
  });
  const warn = $('#p2-warning') || $('.p2-save small');
  const result = $('#p2-result') || warn;
  function parse(str, importing = false) {
    const doc = JSON.parse(str);
    const keys = Object.keys(envelope(new Map()));
    if (importing) keys.push('exportedAt');
    check(fields(doc, keys) && doc.product === product && doc.kind === kind && doc.schema === version);
    if (importing) check(timestamp(doc.exportedAt));
    if (list) check(doc.list === list && versionNumber(doc.definition));
    check(Array.isArray(doc.items));
    check(doc.items.length <= (list ? 2000 : 500), list ? labels.Invalid : labels.Limit);
    const rows = new Map();
    let excluded = 0, duplicate = 0;
    for (const row of doc.items) {
      if (list) {
        check(fields(row,['id','version','status','updatedAt']) && typeof row.id === 'string' &&
          /^[a-z][a-z0-9-]{0,79}$/.test(row.id) && versionNumber(row.version) &&
          typeof row.status === 'string' && Object.keys(states).includes(row.status));
      } else {
        check(fields(row,['id','path','lang','read','savedAt','updatedAt']) && ['ko','ja','en'].includes(row.lang) &&
          typeof row.id === 'string' && typeof row.path === 'string' && typeof row.read === 'boolean' &&
          timestamp(row.savedAt));
        const path = pathFor(row.path, row.lang);
        if (!path || row.id !== row.lang+':'+path || row.path !== path) {
          check(importing);
          excluded++;
          continue;
        }
      }
      check(timestamp(row.updatedAt));
      const id = identity(row);
      if (rows.has(id)) {
        check(importing && equal(rows.get(id),row));
        duplicate++;
      } else rows.set(id,row);
    }
    return {rows,excluded,duplicate};
  }
  const equal = (a,b) => Object.keys(a).every(k=>a[k] === b[k]);
  let rows = new Map(), temporary = false;
  function mayWrite() {
    const raw = localStorage.getItem(marker);
    if (raw !== null) {
      const m = JSON.parse(raw);
      check(fields(m,['schema','minimumWriter']) && m.schema === version &&
        versionNumber(m.minimumWriter) && m.minimumWriter <= version);
    }
  }
  function fallback() {
    temporary = true;
    warn.textContent = labels.Temp;
    if ($('.p2-note')) $('.p2-note').hidden = true;
  }
  function refresh() {
    if (!temporary) {
      try {
        mayWrite();
        const raw = localStorage.getItem(key);
        rows = raw === null ? new Map() : parse(raw).rows;
        if (!navigator.locks?.request) fallback();
      } catch { fallback(); }
    }
    paint(rows,temporary);
  }
  window.addEventListener('storage',e=>{
    if (!e.key || [key,marker].includes(e.key)) refresh();
  });
  window.addEventListener('pageshow',refresh);
  refresh();
  const snapshot = () => JSON.stringify(envelope(rows));
  async function change(mutate, expected, done) {
    function commit() {
      refresh();
      if (expected !== undefined && expected !== snapshot()) {
        result.textContent = labels.Stale;
        return;
      }
      const next = new Map(rows);
      mutate(next);
      const data = JSON.stringify(envelope(next));
      parse(data);
      if (!temporary) {
        try {
          mayWrite();
          localStorage.setItem(key,data);
          check(localStorage.getItem(key) === data);
        } catch { fallback(); }
      }
      rows = next;
      paint(rows,temporary);
      if (done && (!temporary || result !== warn)) result.textContent = done;
    }
    try {
      if (temporary) commit();
      else await navigator.locks.request(prefix+'write', commit);
    } catch (err) {
      if (err.message === labels.Limit || err.message === labels.Invalid) result.textContent = err.message;
      else { fallback(); paint(rows,true); }
    }
  }
  function connect(describe) {
    $('.p2-transfer').hidden = false;
    $('#p2-reset').onclick = () => {
      const before = snapshot();
      if (confirm(document.querySelector('h1').textContent.trim()+' · '+$('#p2-reset').textContent+' ('+rows.size+')?'))
        change(next=>next.clear(),before);
    };
    $('#p2-export').onclick = () => {
      const blob = new Blob([JSON.stringify({...envelope(rows),exportedAt:new Date().toISOString()},null,2)],
        {type:'application/json'});
      if (blob.size > limit) { result.textContent = labels.Invalid; return; }
      const link = node('a');
      link.href = URL.createObjectURL(blob);
      link.download = 'plura-'+(list || kind)+'-v1.json';
      link.click();
      setTimeout(()=>URL.revokeObjectURL(link.href),30000);
    };
    const dialog = $('#p2-preview'), details = $('#p2-changes');
    $('#p2-cancel').onclick = () => dialog.close();
    $('#p2-import').onchange = async event => {
      const file = event.target.files[0];
      event.target.value = '';
      if (!file) return;
      result.textContent = '';
      try {
        check(file.size <= limit);
        const input = parse(await file.text(),true);
        const before = snapshot();
        const additions = new Map(), conflicts = new Map();
        for (const [id,row] of input.rows) {
          if (!rows.has(id)) additions.set(id,row);
          else if (equal(rows.get(id),row)) input.duplicate++;
          else conflicts.set(id,row);
        }
        check(rows.size+additions.size <= (list ? 2000 : 500),list ? labels.Invalid : labels.Limit);
        const summary = labels.Added+' '+additions.size+' · '+labels.Duplicate+' '+input.duplicate+
          ' · '+labels.Changed+' '+conflicts.size+' · '+labels.Excluded+' '+input.excluded;
        details.replaceChildren(node('strong',summary));
        for (const row of additions.values()) details.append(node('p','+ '+describe(row)));
        const choices = [];
        if (conflicts.size) details.append(node('p',labels.Conflict));
        for (const [id,row] of conflicts) {
          const label = node('label'), box = node('input');
          box.type = 'checkbox';
          label.append(box,' '+describe(rows.get(id))+' → '+describe(row));
          details.append(label);
          choices.push({id,row,box});
        }
        $('#p2-apply').onclick = () => {
          dialog.close();
          change(next=>{
            for (const [id,row] of additions) next.set(id,row);
            for (const {id,row,box} of choices) if (box.checked) next.set(id,row);
          },before,labels.Imported+' '+(additions.size+choices.filter(c=>c.box.checked).length));
        };
        dialog.showModal();
        details.scrollTop = 0;
      } catch (err) { result.textContent = err.message === labels.Limit ? labels.Limit : labels.Invalid; }
    };
  }
  return {change,connect};
}
