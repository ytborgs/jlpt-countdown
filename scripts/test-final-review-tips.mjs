import { execFileSync } from 'node:child_process';
import assert from 'node:assert/strict';
import fs from 'node:fs';
const root = new URL('../', import.meta.url);
const read = path => fs.readFileSync(new URL(path, root), 'utf8');
const release = read('release.js').match(/RELEASE = '(\d+)'/)[1];
const doc = JSON.parse(read('scripts/data/final-review-tips.json'));
const html = read('exam-final-review.html');
assert.equal(doc.answer_source, 'linguistic');
assert.notEqual(doc.review_status, 'verified');
assert.equal(doc.source_document.file_published, false);
assert.equal(doc.groups.length, 7);
const cards = doc.groups.flatMap(g => g.cards);
assert.equal(cards.length, 24);
assert.equal(new Set(cards.map(c => c.id)).size, cards.length);
for (const c of cards) {
  assert(c.title && c.summary);
  assert(c.source_pages.every(p => Number.isInteger(p) && p >= 1 && p <= 56));
  assert(html.includes(`id="${c.id}"`), c.id);
  for (const pair of c.signals || []) assert(pair.length === 2 && pair.every(Boolean));
  if (c.star) {
    const s = c.star;
    assert.equal((s.stem_jp.match(/＿＿|★/g) || []).length, 4);
    assert.deepEqual([...s.correct_order].sort(), s.choices.map(c => c.key).sort());
    assert.equal(s.correct_order[s.star_position - 1], s.correct_answer);
    const byKey = Object.fromEntries(s.choices.map(c => [c.key, c.text_jp]));
    assert(s.completed_jp.includes(s.correct_order.map(k => byKey[k]).join('')));
    assert.equal(s.correct_answer, '2');
  }
}
assert(html.includes('href="#sec-star-tips"'));
assert(html.includes('id="sec-star-tips"'));
assert.equal((html.match(/class="lesson-card review-tip-card"/g) || []).length, cards.length);
assert.equal(cards.filter(c => c.id.startsWith('tip-reading-') && ['action','reason','purpose','advice','change','main-point'].some(s => c.id.endsWith(s))).length, 6);
assert(!html.includes('giọng cao lên đa số là đồng ý'));
assert(!html.includes('thanh Hán–Việt để dự đoán'));
assert(html.includes(`exam-final-review.css?v=${release}-tips-9`));
assert(read('sw.js').includes('exam-final-review.css?v=${RELEASE}-tips-9'));
for (const id of ['sec-plan','sec-top100','sec-reuse','sec-grammar','sec-traps','sec-tech','sec-listening','sec-star-tips','sec-practice']) {
  assert(html.includes(`id="${id}"`));
  assert(html.includes(`href="#${id}"`));
}
assert.equal((html.match(/class="review-section" open/g) || []).length, 10);
assert(html.includes(`exam-final-review.js?v=${release}-sections-3`));
assert(read('sw.js').includes('exam-final-review.js?v=${RELEASE}-sections-3'));
assert(!read('exam-final-review.css').includes('#sec-listening { margin-top:28px; scroll-margin-top:16px; }'));
assert(html.includes('95/180') && html.includes('19/60'));
for (const c of cards) for (const id of c.reference_ids || []) assert(doc.references.some(r => r.id === id));
console.log('test-final-review-tips PASS: 7 groups, 24 cards, consistent star answer and preserved source status');

// Exercise actual navigation code against closed sections and a nested target.
const { runInNewContext } = await import('node:vm');
const navCode = read('exam-final-review.js').slice(read('exam-final-review.js').indexOf('function openReviewTarget('));
assert(navCode);
const callbacks = {}, windowEvents = {}, frames = [];
const readingDetails = { tagName: 'DETAILS', open: false, parentElement: null };
const nested = { tagName: 'DETAILS', open: false, parentElement: readingDetails, querySelector: () => null, scrollIntoView() { this.scrolled = true; } };
const listeningDetails = { open: false };
const listening = { parentElement: null, querySelector: () => listeningDetails, scrollIntoView() { this.scrolled = true; } };
const docMock = { getElementById: id => ({ 'sec-listening': listening, 'tip-reading-action': nested })[id], addEventListener: (type, fn) => { callbacks[type] = fn; } };
const winMock = { location: { hash: '#sec-listening' }, addEventListener: (type, fn) => { windowEvents[type] = fn; } };
runInNewContext(navCode, { document: docMock, window: winMock, requestAnimationFrame: fn => frames.push(fn) });
assert(listeningDetails.open, 'initial deep link reveals closed section');
frames.shift()(); assert(listening.scrolled);
listeningDetails.open = false;
callbacks.change({target: { matches: () => true, value: '#sec-listening' }});
assert(listeningDetails.open, 'select reveals section even when hash has not changed');
callbacks.click({target: { closest: () => ({ getAttribute: () => '#tip-reading-action' }) }});
assert(readingDetails.open, 'in-page links reveal ancestor details');
assert(nested.open, 'theory jump opens the target card itself');
winMock.location.hash = '#%E0%A4%A';
assert.doesNotThrow(() => windowEvents.hashchange(), 'malformed hash must not crash progress UI');
console.log('test-final-review-navigation PASS: deep link, dropdown, ancestor expansion, invalid hash');

execFileSync('python3', [new URL('test-final-review-structure.py', import.meta.url).pathname], { stdio: 'inherit' });

execFileSync('python3', [new URL('test-final-review-theory.py', import.meta.url).pathname], { stdio: 'inherit' });

execFileSync('python3', [new URL('test-final-review-condensed.py', import.meta.url).pathname], { stdio: 'inherit' });

// Wrapped/hidden headings reserve the correct space for nested deep links.
const headingCode = read('exam-final-review.js').slice(read('exam-final-review.js').indexOf('function setupReviewSectionHeaders()')).split('// Numbered section navigation')[0];
const measured = new Map();
const heading = { offsetHeight: 72, parentElement: { style: { setProperty: (key, value) => measured.set(key, value) } } };
let observed, resized;
runInNewContext(headingCode, {
  document: { querySelectorAll: () => [heading] },
  window: { ResizeObserver: true },
  ResizeObserver: class {
    constructor(callback) { resized = callback; }
    observe(target) { observed = target; }
  },
});
assert.equal(observed, heading);
assert.equal(measured.get('--review-section-title-height'), '72px');
heading.offsetHeight = 104; resized([{ target: heading }]);
assert.equal(measured.get('--review-section-title-height'), '104px');
heading.offsetHeight = 0; resized([{ target: heading }]);
assert.equal(measured.get('--review-section-title-height'), '104px');
const stickyCSS = read('exam-final-review.css');
assert(stickyCSS.includes('.exam-compact-review .review-section[open] > .review-section-title'));
assert(stickyCSS.includes('position:sticky; top:var(--review-header-height, 120px); z-index:20;'));
assert(stickyCSS.includes('var(--review-section-title-height,64px) + 12px'));
console.log('test-sticky-section-headings PASS: wrapped heights, hidden sections and nested anchor offset');
