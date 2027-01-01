const q = s => document.querySelector(s);
const items = [...document.querySelectorAll('#options label')];
const translated = [...document.querySelectorAll('[data-ru]')];
translated.forEach(node => node.dataset.en = node.textContent);
let ru = location.search === '?lang=ru' || (location.search !== '?lang=en' && navigator.language.startsWith('ru'));
let timer;
function display() {
  clearTimeout(timer);
  const active = items.filter(l => l.querySelector('input').checked);
  const rows = active.map(l => (l === items[1] ? '- [ ] ' : '- ') + l.lastElementChild.textContent);
  q('#preview').textContent = rows.length ? '# Orbit\n' + rows.join('\n') :
     (ru ? 'Выбери хотя бы одну запись.' : 'Select at least one entry.');
  q('#counter').textContent = active.length + ' / ' + items.length;
  q('#copy').disabled = !active.length;
  q('#status').textContent = q('#status').dataset[ru ? 'ru' : 'en'];
}
function translate(){
  document.documentElement.lang = ru ? 'ru' : 'en';
  translated.forEach(node => node.textContent = node.dataset[ru ? 'ru' : 'en']);
  q('#lang').textContent = ru ? 'EN' : 'RU';
  q('#guide').href = 'https://github.com/serg8989/AgentMemory' + (ru ? '/blob/main/docs/ru.md' : '#run-locally');
  display();
}
q('#options').onchange = display;
q('#lang').onclick = () => {ru = !ru; translate();};
q('#copy').onclick = async () => {
  try {
    await navigator.clipboard.writeText(q('#preview').textContent);
    q('#status').textContent = ru ? 'Скопировано. Вставь текст в новый чат.' : 'Copied. Paste it into a fresh chat.';
  } catch {
    const range = document.createRange();
    range.selectNodeContents(q('#preview'));
    const selection = getSelection();
    selection.removeAllRanges();
    selection.addRange(range);
    q('#status').textContent = ru ? 'Скопируй выделенный текст.' : 'Copy the highlighted text manually.';
  }
  clearTimeout(timer);
  timer = setTimeout(display, 5000);
};
translate();
