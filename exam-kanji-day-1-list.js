import { KNOWN_KEY, loadStudyKnown, patchStudyKnown } from './study-storage.js?v=78';
import { attachExamPrepStats } from './exam-prep-list-stats.js?v=78';

const topicId = 'exam-kanji-day-1-list';
const entries = [...document.querySelectorAll('main .entry')];
const controls = new Map();
const counter = document.createElement('p');
counter.className = 'review-known-count';
counter.setAttribute('aria-live', 'polite');
document.querySelector('.review-header').append(counter);

function updateCount() {
  const count = [...controls.values()].filter(input => input.checked).length;
  counter.textContent = `Đã nhớ ${count} · Còn ${entries.length - count} / ${entries.length}`;
}

for (const entry of entries) {
  const label = document.createElement('label');
  label.className = 'review-known-toggle';
  const input = document.createElement('input');
  input.type = 'checkbox';
  input.setAttribute('aria-label', `Đã nhớ mục ${entry.id.slice(1)}`);
  const text = document.createElement('span');
  text.textContent = 'Đã nhớ';
  label.append(input, text);
  entry.querySelector('.body').append(label);
  controls.set(entry.id, input);
  input.addEventListener('change', () => {
    entry.classList.toggle('is-known', input.checked);
    patchStudyKnown(topicId, entry.id, input.checked);
    updateCount();
  });
}

function restoreKnown() {
  const saved = loadStudyKnown()[topicId] || {};
  for (const entry of entries) {
    const checked = saved[entry.id] === true;
    controls.get(entry.id).checked = checked;
    entry.classList.toggle('is-known', checked);
  }
  updateCount();
}
restoreKnown();
window.addEventListener('pageshow', restoreKnown);
window.addEventListener('storage', event => {
  if (event.key === KNOWN_KEY || event.key === null) restoreKnown();
});
// Keep jump links below the sticky header as the counter/font size changes.
const header = document.querySelector('.review-header');
const syncHeader = () => document.documentElement.style.setProperty('--review-header-height', header.offsetHeight + 'px');
syncHeader();
if ('ResizeObserver' in window) new ResizeObserver(syncHeader).observe(header);
attachExamPrepStats();
