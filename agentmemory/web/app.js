'use strict';
const $ = id => document.getElementById(id);
let lang = sessionStorage.lang || (navigator.language.startsWith('ru') ? 'ru' : 'en');
const labels = {
  auto:['MCP enabled locally · Saving requires client approval','MCP включён локально · Нужны разрешения в клиентах'],
  paused:['MCP paused · Saving and recall are off','MCP на паузе · Запись и чтение отключены'],
  pause:['Pause','Пауза'], resume:['Resume','Возобновить'],
  resumeConfirm:['Allow both clients to save final replies and read project history again?',
    'Разрешить обоим клиентам снова сохранять ответы и читать историю проекта?'],
  projects:['Projects','Проекты'], newProject:['New project','Новый проект'],
  sample:['Try demo','Открыть демо'], local:['Local storage','На устройстве'],
  workspace:['Workspace','Рабочая область'], refresh:['Refresh','Обновить'],
  welcome:['Pick up where you left off','Продолжай с того же места'],
  intro:['Save decisions, tasks and notes on this device. Pick what to share with your next coding agent.',
         'Сохраняй решения, задачи и заметки на этом компьютере. Выбирай, что передать следующему агенту.'],
  newEntry:['Add memory','Добавить запись'], handoff:['Context handoff','Передача контекста'],
  hint:['Review the Markdown, then paste it into Codex, Claude Code or Cursor.',
        'Проверь текст и вставь его в Codex, Claude Code или Cursor.'],
  copy:['Copy context','Скопировать контекст'], name:['Project name','Название проекта'],
  cancel:['Cancel','Отмена'], create:['Create','Создать'], save:['Save','Сохранить'],
  type:['Type','Тип'], author:['Author label','Автор'], content:['Content','Текст'],
  privacy:['Stored locally in plain text. Leave out passwords and keys.',
           'Текст хранится локально без шифрования. Не добавляй пароли и ключи.'],
  decision:['Decision','Решение'], task:['Task','Задача'], note:['Note','Заметка'],
  decisions:['Decisions','Решения'], tasks:['Tasks','Задачи'], notes:['Notes','Заметки'],
  all:['All','Все'], done:['Done','Готово'], search:['Search memories','Поиск по записям'],
  edit:['Edit','Изменить'], delete:['Delete','Удалить'], reopen:['Reopen','Вернуть'],
  complete:['Complete','Завершить'], include:['Include','В сводку'],
  confirm:['Delete this entry permanently?','Удалить запись навсегда?'],
  empty:['No memories yet','Записей пока нет'], first:['Add a decision, a task or a note to get started.',
         'Добавь первое решение, задачу или заметку.'],
  noResults:['No matching entries','Совпадений нет'], selected:['Selected','Выбрано'],
  clear:['Clear','Снять выбор'], select:['Select all','Выбрать все'],
  copied:['Context copied','Контекст скопирован'], choose:['Select entries to preview your handoff.',
          'Выбери записи для предпросмотра сводки.'],
  failed:['Copy failed. Select the preview text or download the file.',
          'Не удалось скопировать. Выдели текст или скачай файл.'],
  offline:['Reopen the private URL from the terminal.','Открой ссылку из терминала заново.'],
  duplicate:['Project already exists','Проект уже существует']
};
const t = key => labels[key][lang === 'ru' ? 1 : 0];
const paths = {
  plus:'M12 5v14M5 12h14', box:'M3 7l9-5 9 5v10l-9 5-9-5zM3 7l9 5 9-5M12 12v10',
  folder:'M2 6V4h8l2 3h10v13H2z', refresh:'M21 4v6h-6M20 10a8 8 0 1 0-1 7',
  search:'M17 17l5 5M18 10a8 8 0 1 1-16 0 8 8 0 0 1 16 0',
  layers:'M2 7l10-5 10 5-10 5zM2 12l10 5 10-5M2 17l10 5 10-5',
  send:'M3 10L22 2l-8 20-3-9zM11 13L22 2',
  copy:'M9 9h12v12H9zM5 15H3V3h12v2', download:'M12 3v12M7 10l5 5 5-5M3 16v5h18v-5',
  edit:'M4 16L17 3l4 4L8 20l-5 1zM14 6l4 4',
  delete:'M3 6h18M9 6V3h6v3M6 6l1 15h10l1-15M10 10v7M14 10v7'
};
function icon(key) {
  const svg = document.createElementNS('http://www.w3.org/2000/svg','svg');
  const path = document.createElementNS(svg.namespaceURI,'path');
  for (const [k,v] of Object.entries({width:17,height:17,viewBox:'0 0 24 24',fill:'none',
         stroke:'currentColor','stroke-width':1.8,'stroke-linejoin':'round','stroke-linecap':'round'}))
    svg.setAttribute(k,v);
  path.setAttribute('d',paths[key]);
  svg.append(path);
  return svg;
}
function el(tag, text='', cls='') {
  const node = document.createElement(tag);
  node.className = cls;
  node.textContent = text;
  return node;
}
function button(text, fn, cls='') {
  const b = el('button',text,cls);
  b.onclick = fn;
  return b;
}
function translate() {
  document.documentElement.lang = lang;
  document.querySelectorAll('[data-i]').forEach(n => n.textContent = t(n.dataset.i));
  document.querySelectorAll('[data-tip]').forEach(n => {
    n.title = t(n.dataset.tip);
    n.setAttribute('aria-label',n.title);
  });
  document.querySelectorAll('[data-icon]').forEach(n => {
    n.querySelector('svg')?.remove();
    n.prepend(icon(n.dataset.icon));
  });
  $('search').placeholder = t('search');
  $('lang').textContent = lang === 'ru' ? 'EN' : 'RU';
}
const token = location.hash.slice(1) || sessionStorage.token || '';
sessionStorage.token = token;
history.replaceState(null,'','/');
let state = {projects:[], entries:[], project:null};
let chosen = new Set(), filter = 'all', editing, timer, previewVersion = 0, busy = false;
function notify(msg) {
  const toast = $('toast');
  (document.querySelector('dialog[open]') || document.body).append(toast);
  toast.textContent = msg;
  toast.hidden = false;
  clearTimeout(timer);
  timer = setTimeout(() => toast.hidden = true, 3800);
}
async function api(payload) {
  const response = await fetch('/api', {method:'POST', headers:{
    'Content-Type':'application/json','X-AgentMemory':token
  }, body:JSON.stringify(payload)});
  const result = await response.json();
  if (response.status === 403) throw Error(t('offline'));
  if (!response.ok) throw Error(result.error === labels.duplicate[0] ? t('duplicate') : result.error);
  return result;
}
async function update(op, values={}) {
  if (busy) return false;
  busy = true;
  try {
    const data = await api({op,project:state.project,...values});
    const switched = data.project !== state.project;
    state = data;
    if (switched || op === 'add') {
      filter = 'all';
      $('search').value = '';
    }
    if (switched) chosen = new Set(op === 'demo' ? activeIds() : []);
    else chosen = new Set(activeIds().filter(id => chosen.has(id)));
    render();
    return true;
  } catch (e) {
    notify(e.message);
    return false;
  } finally {
    busy = false;
  }
}
function activeIds() {
  return state.entries.filter(r => !r.done).map(r => r.id);
}
function render() {
  const p = state.projects.find(p => p.id === state.project);
  $('welcome').hidden = !!p;
  $('workspace').hidden = !p;
  $('search').disabled = !p;
  $('sample').hidden = !p || state.projects.some(p => p.name === 'Orbit · Demo');
  $('projects').replaceChildren(...state.projects.map(row => {
    const b = button('', () => update('load',{project:row.id}), row.id === p.id ? 'active' : '');
    b.append(el('b','#'),el('span',row.name),el('strong',row.total));
    b.title = row.name;
    return b;
  }));
  if (!p) return;
  $('title').textContent = p.name;
  $('automation').hidden = p.automatic == null;
  $('automation').classList.toggle('paused', !p.automatic);
  $('autoStatus').textContent = t(p.automatic ? 'auto' : 'paused');
  $('autoToggle').textContent = t(p.automatic ? 'pause' : 'resume');
  $('autoToggle').onclick = () => {
    if (p.automatic || confirm(t('resumeConfirm'))) update(p.automatic ? 'pause' : 'resume');
  };
  renderList();
  preview();
}
function renderList() {
  const query = $('search').value.trim().toLowerCase();
  const entries = state.entries.filter(r => (r.body+' '+r.author).toLowerCase().includes(query));
  const matches = (r, key) => key === 'all' || (r.done ? key === 'done' : r.kind+'s' === key);
  $('filters').replaceChildren(...['all','decisions','tasks','notes','done'].map(key => {
    const b = button(t(key), () => { filter=key; renderList(); }, filter === key ? 'active' : '');
    b.append(el('small',entries.filter(r => matches(r,key)).length));
    return b;
  }));
  const rows = entries.filter(r => matches(r,filter));
  $('list').replaceChildren(...rows.map(card));
  if (!rows.length) {
    const empty = el('div','','empty');
    empty.append(el('strong',t(state.entries.length ? 'noResults' : 'empty')));
    if (!state.entries.length) empty.append(el('p',t('first')));
    $('list').append(empty);
  }
}
function card(row) {
  const a = el('article','',row.done ? 'finished' : '');
  const meta = el('div','','meta');
  const date = new Date(row.created).toLocaleString(lang,{month:'short',day:'numeric',hour:'2-digit',minute:'2-digit'});
  meta.append(el('span', t(row.done ? 'done' : row.kind), 'badge '+row.kind),
              el('span',row.author),el('time',date));
  const tools = el('div','','tools');
  const label = el('label');
  if (!row.done) {
    const checkbox = el('input');
    checkbox.type = 'checkbox';
    checkbox.checked = chosen.has(row.id);
    checkbox.onchange = () => {
      if (checkbox.checked) chosen.add(row.id);
      else chosen.delete(row.id);
      preview();
    };
    label.append(checkbox,t('include'));
  }
  tools.append(label);
  if (row.kind === 'task') tools.append(button(t(row.done ? 'reopen' : 'complete'),
      () => update(row.done ? 'reopen' : 'done',{id:row.id})));
  for (const key of ['edit','delete']) {
    const b = button('', () => {
      if (key === 'edit') editor(row);
      else if (confirm(t('confirm'))) update('delete',{id:row.id});
    });
    b.title = t(key);
    b.setAttribute('aria-label',b.title);
    b.append(icon(key));
    tools.append(b);
  }
  a.append(meta,el('div',row.body,'body'),tools);
  return a;
}
async function preview() {
  const version = ++previewVersion;
  const count = activeIds().length;
  $('count').textContent = t('selected')+' · '+chosen.size+' / '+count;
  $('select').textContent = t(chosen.size === count && count ? 'clear' : 'select');
  $('select').disabled = count === 0;
  $('save').disabled = $('copy').disabled = true;
  $('preview').textContent = chosen.size ? '…' : t('choose');
  if (!chosen.size) return;
  try {
    const result = await api({op:'handoff',project:state.project,ids:[...chosen]});
    if (version !== previewVersion) return;
    $('preview').textContent = result.text;
    $('save').disabled = $('copy').disabled = false;
  } catch (e) {
    if (version === previewVersion) $('preview').textContent = e.message;
  }
}
function editor(row) {
  editing = row?.id;
  $('editorTitle').textContent = t(editing ? 'edit' : 'newEntry');
  $('metadata').hidden = !!editing;
  $('kind').value = row?.kind || 'decision';
  $('author').value = row?.author || 'Me';
  $('body').value = row?.body || '';
  $('entryDialog').showModal();
}
$('newEntry').onclick = () => editor();
$('entryForm').onsubmit = async e => {
  e.preventDefault();
  const ok = await update(editing ? 'edit' : 'add', {id:editing,kind:$('kind').value,
      author:$('author').value,body:$('body').value});
  if (ok) $('entryDialog').close();
};
$('newProject').onclick = $('start').onclick = () => {
  $('name').value = '';
  $('projectDialog').showModal();
};
$('projectForm').onsubmit = async e => {
  e.preventDefault();
  if (await update('create',{name:$('name').value})) $('projectDialog').close();
};
document.querySelectorAll('dialog button[type=button]').forEach(b => b.onclick = () => b.closest('dialog').close());
$('sample').onclick = $('try').onclick = () => update('demo');
$('refresh').onclick = () => update('load');
document.addEventListener('visibilitychange', () => {
  if (!document.hidden && !document.querySelector('dialog[open]') &&
      state.projects.some(p => p.id === state.project && p.automatic != null)) update('load');
});
$('lang').onclick = () => {
  sessionStorage.lang = lang = lang === 'ru' ? 'en' : 'ru';
  translate();
  render();
};
$('search').oninput = renderList;
document.addEventListener('keydown',e => {
  if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k' && !document.querySelector('dialog[open]')) {
    e.preventDefault();
    $('search').focus();
  }
});
$('select').onclick = () => {
  const ids = activeIds();
  chosen = new Set(chosen.size === ids.length ? [] : ids);
  renderList();
  preview();
};
$('copy').onclick = async () => {
  try {
    await navigator.clipboard.writeText($('preview').textContent);
    notify(t('copied'));
  } catch { notify(t('failed')); }
};
$('save').onclick = () => {
  const link = el('a');
  link.href = URL.createObjectURL(new Blob([$('preview').textContent],{type:'text/markdown;charset=utf-8'}));
  link.download = 'handoff.md';
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href),1000);
};
translate();
update('load');
