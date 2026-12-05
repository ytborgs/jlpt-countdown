import { KNOWN_KEY, loadStudyKnown, patchStudyKnown } from './study-storage.js?v=83';
import { isEntryKnown, parseSyncTargets, setEntryKnown } from './exam-final-review-sync.js?v=83';

const topicId = 'exam-final-review';
const filterChips = [...document.querySelectorAll('.filter-chip')];
const counter = document.querySelector('.review-known-count');
const secTop300 = document.querySelector('#sec-top300');
let activeFilter = 'all';

const allEntries = () => [...document.querySelectorAll('.entry')];
const targetsOf = entry => parseSyncTargets(entry.dataset.syncTargets);
const knownOf = (all, entry) => isEntryKnown(all, topicId, entry.id, targetsOf(entry));

function applyFilter() {
  const all = loadStudyKnown();
  for (const entry of allEntries()) {
    const section = entry.dataset.section || 'top100';
    const known = knownOf(all, entry);
    let show = section === 'top100';
    if (activeFilter === 'top300') show = section === 'top300';
    else if (activeFilter === 'missing') show = section === 'top100' && entry.dataset.missing === '1';
    else if (activeFilter === 'unsynced') show = section === 'top100' && entry.dataset.unsynced === '1';
    else if (activeFilter === 'known') show = section === 'top100' && known;
    else if (activeFilter === 'unknown') show = section === 'top100' && !known;
    entry.hidden = !show;
  }
  if (secTop300) secTop300.hidden = activeFilter !== 'top300';
}

function updateCount() {
  const all = loadStudyKnown();
  const top = allEntries().filter(e => e.dataset.section === 'top100');
  const known = top.filter(e => knownOf(all, e)).length;
  const missing = top.filter(e => e.dataset.missing === '1').length;
  const unsynced = top.filter(e => e.dataset.unsynced === '1').length;
  counter.textContent = `Đã nhớ Top 100: ${known} / ${top.length} · Thiếu ở Ngày 1–3: ${missing} · Chưa đồng bộ: ${unsynced}`;
}

for (const entry of allEntries()) {
  const input = entry.querySelector('.review-known-toggle input');
  if (!input) continue;
  input.addEventListener('change', () => {
    entry.classList.toggle('is-known', input.checked);
    setEntryKnown(patchStudyKnown, topicId, entry.id, targetsOf(entry), input.checked);
    updateCount();
    if (activeFilter === 'known' || activeFilter === 'unknown') applyFilter();
  });
}

function restore() {
  const all = loadStudyKnown();
  for (const entry of allEntries()) {
    const on = knownOf(all, entry);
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
// Measure wrapped headings so nested links land below both sticky bars.
function setupReviewSectionHeaders() {
  const headings = [...document.querySelectorAll('.review-section > .review-section-title')];
  const measure = heading => {
    const height = heading.offsetHeight;
    if (height > 0) heading.parentElement.style.setProperty('--review-section-title-height', height + 'px');
  };
  headings.forEach(measure);
  if ('ResizeObserver' in window) {
    const observer = new ResizeObserver(entries => entries.forEach(entry => measure(entry.target)));
    headings.forEach(heading => observer.observe(heading));
  } else {
    window.addEventListener('resize', () => headings.forEach(measure));
  }
}
setupReviewSectionHeaders();
// Numbered section navigation: open the destination before the browser scrolls.
function openReviewTarget(hash) {
  if (!hash || !hash.startsWith('#')) return null;
  let id;
  try { id = decodeURIComponent(hash.slice(1)); } catch { return null; }
  const target = document.getElementById(id);
  if (!target) return null;
  if (target.tagName === 'DETAILS') target.open = true;
  const own = target.querySelector(':scope > .review-section');
  if (own) own.open = true;
  for (let parent = target.parentElement; parent; parent = parent.parentElement) {
    if (parent.tagName === 'DETAILS') parent.open = true;
  }
  return target;
}
function revealReviewHash() {
  const target = openReviewTarget(window.location.hash);
  if (target) requestAnimationFrame(() => target.scrollIntoView({ block: 'start' }));
}
document.addEventListener('click', event => {
  const link = event.target.closest('a[href^="#"]');
  if (link) openReviewTarget(link.getAttribute('href'));
});
document.addEventListener('change', event => {
  if (event.target.matches('.review-jump-label select')) openReviewTarget(event.target.value);
}, true);
window.addEventListener('hashchange', revealReviewHash);
revealReviewHash();
