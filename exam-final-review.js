import { KNOWN_KEY, loadStudyKnown, patchStudyKnown } from './study-storage.js?v=68';

const topicId = 'exam-final-review';
const filterChips = [...document.querySelectorAll('.filter-chip')];
const counter = document.querySelector('.review-known-count');
const secTop300 = document.querySelector('#sec-top300');
let activeFilter = 'all';

function allEntries() {
  return [...document.querySelectorAll('.entry')];
}

function parseSync(el) {
  try {
    const raw = el.dataset.syncTargets || '[]';
    return JSON.parse(raw);
  } catch {
    return [];
  }
}

function syncToDay(entry, on) {
  for (const t of parseSync(entry)) {
    if (t.topic && t.entry) patchStudyKnown(t.topic, t.entry, on);
  }
}

function applyFilter() {
  const knownMap = loadStudyKnown()[topicId] || {};
  for (const entry of allEntries()) {
    const rank = Number(entry.dataset.rank) || 0;
    const isNew = entry.dataset.new === '1';
    const section = entry.dataset.section || 'top100';
    const known = knownMap[entry.id] === true;
    let show = true;
    if (activeFilter === 'top100') show = section === 'top100';
  else if (activeFilter === 'top300') show = section === 'top300';
    else if (activeFilter === 'new') show = isNew;
    else if (activeFilter === 'known') show = known;
    else if (activeFilter === 'unknown') show = !known;
    else if (activeFilter === 'all') show = section === 'top100';
    entry.hidden = !show;
  }
  if (secTop300) secTop300.hidden = activeFilter !== 'top300';
}

function updateCount() {
  const knownMap = loadStudyKnown()[topicId] || {};
  const n = allEntries().filter(e => e.dataset.section === 'top100' && knownMap[e.id]).length;
  counter.textContent = `Đã nhớ Top 100: ${n} / 100 · Mới (chưa có Ngày 1–3): 35`;
}

for (const entry of allEntries()) {
  const input = entry.querySelector('.review-known-toggle input');
  if (!input) continue;
  input.addEventListener('change', () => {
    entry.classList.toggle('is-known', input.checked);
    patchStudyKnown(topicId, entry.id, input.checked);
    syncToDay(entry, input.checked);
    updateCount();
    if (activeFilter === 'known' || activeFilter === 'unknown') applyFilter();
  });
}

function restore() {
  const saved = loadStudyKnown()[topicId] || {};
  for (const entry of allEntries()) {
    const on = saved[entry.id] === true;
    const input = entry.querySelector('.review-known-toggle input');
    if (input) input.checked = on;
    entry.classList.toggle('is-known', on);
  }
  updateCount();
  applyFilter();
}

for (const chip of filterChips) {
  chip.addEventListener('click', () => {
    filterChips.forEach(c => c.classList.toggle('is-active', c === chip));
    activeFilter = chip.dataset.filter || 'all';
    applyFilter();
  });
}

restore();
window.addEventListener('pageshow', restore);
window.addEventListener('storage', ev => {
  if (ev.key === KNOWN_KEY || ev.key === null) restore();
});
