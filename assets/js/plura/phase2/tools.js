import { $, labels as t, node, recordStore, states, pathFor } from './storage.js';

function checklist(root) {
  const controls = new Map();
  const totals = $('#p2-totals');
  for (const item of root.querySelectorAll('.p2-item')) {
    const {key,version} = item.dataset;
    const group = node('div','','p2-choices');
    group.setAttribute('role','radiogroup');
    group.setAttribute('aria-labelledby',key);
    for (const [value,title] of Object.entries(states)) {
      const field = node('input'), label = node('label');
      field.type='radio';
      field.name=key;
      field.value=value;
      field.onchange=()=>store.change(rows=>rows.set(key+'@'+version,{
        id:key,version:Number(version),status:value,updatedAt:new Date().toISOString()
      }));
      label.append(field,title);
      group.append(label);
    }
    const stale = node('strong','기준 변경 · 재확인 필요','p2-stale');
    item.append(stale,group);
    controls.set(key,{item,version,group,stale});
  }
  const store = recordStore(root.dataset.list,Number(root.dataset.version),rows=>{
    const counts = {unreviewed:0,confirmed:0,action_required:0,not_applicable:0};
    const prior = new Set(Array.from(rows.values(),r=>r.id));
    for (const [key,{item,version,group,stale}] of controls) {
      const row = rows.get(key+'@'+version);
      const value = row?.status || 'unreviewed';
      counts[value]++;
      group.querySelector('input[value="'+value+'"]').checked=true;
      item.querySelector('.p2-print-status').textContent='상태 · '+states[value];
      stale.hidden=!!row || !prior.has(key);
    }
    const denominator=controls.size-counts.not_applicable;
    const percentage=denominator ? Math.round(counts.confirmed*100/denominator) : 0;
    $('#p2-progress').textContent=denominator ?
      '확인 완료율 '+percentage+'% ('+counts.confirmed+' / '+denominator+')' : '적용 대상 항목 없음';
    $('progress').value=percentage;
    $('progress').hidden=!denominator;
    totals.replaceChildren(...Object.keys(states).map(k=>node('span',states[k]+' '+counts[k])));
  });
  store.connect(row=>(controls.get(row.id)?.item.querySelector('h2').textContent || row.id)+
    ' v'+row.version+' · '+states[row.status]);
  $('.p2-summary').hidden=false;
  $('#p2-print').hidden=false;
  $('#p2-print').onclick=()=>window.print();
  window.addEventListener('beforeprint',()=>{
    $('#p2-printed').textContent='출력 시각 '+new Date().toLocaleString('ko-KR');
  });
}

function bookmark(root) {
  const lang=root.dataset.lang, path=pathFor(root.dataset.url,lang), id=lang+':'+path;
  if (!path) return;
  const button=$('.p2-bookmark'), note=root.querySelector('small');
  const store=recordStore(null,null,(rows,temporary)=>{
    button.setAttribute('aria-pressed',String(rows.has(id)));
    button.textContent=rows.has(id) ? (temporary ? t.Remove : t.Saved) : t.Save;
    if (!temporary) note.textContent='';
  });
  button.hidden=false;
  button.onclick=()=>{
    const remove=button.getAttribute('aria-pressed')==='true';
    store.change(rows=>{
      if (remove) rows.delete(id);
      else if (!rows.has(id)) {
        const now=new Date().toISOString();
        rows.set(id,{id,lang,path,read:false,savedAt:now,updatedAt:now});
      }
    },undefined,remove ? t.Unsaved : t.Saved);
  };
}

async function library(root) {
  const manifest=new Map();
  const list=$('#p2-books'), count=$('#p2-count');
  const language=$('#p2-language'), state=$('#p2-state'), topic=$('#p2-topic');
  try {
    const file=await fetch(root.dataset.index,{credentials:'omit'});
    if (!file.ok) throw Error();
    const articles=await file.json();
    for (const post of articles) {
      const path=pathFor(post.path,post.lang);
      if (path) manifest.set(path,post);
    }
    for (const post of articles) for (const alias of post.aliases || []) {
      const key=pathFor(alias,post.lang);
      if (key && !manifest.has(key)) manifest.set(key,post);
    }
  } catch { $('#p2-result').textContent=t.Unavailable; }
  const postName=row=>manifest.get(row.path)?.title || t.Unavailable+' · '+row.path;
  let current;
  function action(text,callback,cls='') {
    const button=node('button',text,'p2-button '+cls);
    button.type='button';
    button.onclick=callback;
    return button;
  }
  function render(rows) {
    current=rows;
    const entries=Array.from(rows.values()).sort((a,b)=>b.savedAt.localeCompare(a.savedAt));
    list.replaceChildren();
    for (const row of entries) {
      const post=manifest.get(row.path);
      if ((language.value && language.value!==row.lang) ||
          (state.value && (state.value==='read')!==row.read) ||
          (topic.value && !post?.topics?.includes(topic.value))) continue;
      const li=node('li'), heading=node('h2'), name=node(post?'a':'span',postName(row));
      if (post) { name.href=post.path; name.lang=post.lang; }
      heading.append(name);
      const meta=node('span',row.lang.toUpperCase()+' · '+(row.read?t.Read:t.Unread)+' · '+
        new Date(row.savedAt).toLocaleDateString(document.documentElement.lang),'p2-index');
      const actions=node('div','','p2-actions');
      actions.append(action(row.read?t.Unmark:t.Mark,()=>{
        const index=[...list.children].indexOf(li);
        store.change(next=>{
          const latest=next.get(row.id);
          if (latest) next.set(row.id,{...latest,read:!row.read,updatedAt:new Date().toISOString()});
        }).then(()=>list.children[index]?.querySelector('button')?.focus({preventScroll:true}));
      }),action(t.Remove,()=>store.change(next=>next.delete(row.id)),'p2-danger'));
      li.append(meta,heading,actions);
      list.append(li);
    }
    count.textContent=!rows.size?t.Empty:list.children.length?list.children.length+' / '+rows.size:t.None;
  }
  const store=recordStore(null,null,render);
  store.connect(row=>postName(row)+' · '+(row.read?t.Read:t.Unread)+' · '+row.updatedAt);
  $('.p2-filters').hidden=false;
  for (const input of [language,state,topic]) input.onchange=()=>render(current);
  $('#p2-unfilter').onclick=()=>{
    language.value=state.value=topic.value='';
    render(current);
  };
}

function terms() {
  const keyword=$('#p2-keyword');
  if (keyword) {
    $('.p2-search').hidden=false;
    const entries=[...document.querySelectorAll('.p2-entry')];
    function filter() {
      const query=keyword.value.toLowerCase().trim();
      for (const item of entries) item.hidden=!(item.textContent+' '+item.dataset.alias).toLowerCase().includes(query);
      const n=entries.filter(e=>!e.hidden).length;
      $('#p2-matches').textContent=n ? n+' / '+entries.length : t.None;
    }
    keyword.oninput=filter;
    window.addEventListener('hashchange',()=>{keyword.value='';filter();document.querySelector(':target')?.scrollIntoView();});
    filter();
  }
  if (!window.HTMLDialogElement) return;
  for (const link of document.querySelectorAll('a.p2-term')) {
    link.setAttribute('aria-haspopup','dialog');
    link.onclick=e=>{
      if (e.ctrlKey || e.metaKey || e.altKey || e.shiftKey || e.button) return;
      e.preventDefault();
      const panel=node('dialog','','p2-popup'), title=node('h2',link.textContent);
      title.id='p2-heading';
      panel.setAttribute('aria-labelledby',title.id);
      const close=node('button',t.Close,'p2-button'), full=node('a',t.More+' →');
      full.href=link.href;
      close.onclick=()=>panel.close();
      panel.onclose=()=>{panel.remove();link.focus({preventScroll:true});};
      const actions=node('div','','p2-actions');
      actions.append(full,close);
      panel.append(title,node('strong',link.dataset.full),node('p',link.dataset.definition),actions);
      document.body.append(panel);
      panel.showModal();
    };
  }
}

for (const button of document.querySelectorAll('.p2-copy')) {
  button.hidden=false;
  button.onclick=async()=>{
    const address=button.closest('.p2-feed').querySelector('.p2-address');
    const note=button.parentElement.querySelector('[role=status]');
    try {
      await navigator.clipboard.writeText(address.href);
      note.textContent=button.dataset.done;
    } catch {
      window.getSelection()?.selectAllChildren(address);
      note.textContent=t.Manual;
    }
  };
}
if ($('.p2-check')) checklist($('.p2-check'));
if ($('.p2-library')) library($('.p2-library'));
if ($('.p2-save')) bookmark($('.p2-save'));
terms();
