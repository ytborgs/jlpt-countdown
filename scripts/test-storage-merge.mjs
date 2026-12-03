#!/usr/bin/env node
/** Smoke test for multi-tab progress merge (no DOM). */
import assert from 'assert';

const store = new Map();
globalThis.localStorage = {
  getItem: key => (store.has(key) ? store.get(key) : null),
  setItem: (key, value) => { store.set(key, String(value)); },
  removeItem: key => { store.delete(key); },
};

const { saveStudyProgress, loadStudyProgress } = await import('../study-storage.js');

saveStudyProgress('near-synonyms', new Map([['a', '1']]), new Map([['a', 'ok']]));
saveStudyProgress('near-synonyms', new Map([['b', '2']]), new Map([['b', 'wrong']]));
const merged = loadStudyProgress()['near-synonyms'];
assert.equal(merged.selections.a, '1');
assert.equal(merged.selections.b, '2');
assert.equal(merged.results.a, 'ok');
assert.equal(merged.results.b, 'wrong');

saveStudyProgress('near-synonyms', new Map(), new Map(), { replace: true });
assert.deepEqual(loadStudyProgress()['near-synonyms'].selections, {});
console.log('test-storage-merge PASS');

const { STORAGE_KEY, KNOWN_KEY, topicCatalogProgress, hydrateStudyProgress } = await import('../study-storage.js');
const changed = 'final-review-q-2015-T07-19';
const unchanged = 'final-review-q-2017-T07-8';
const grammarId = 'grammar-day-4-q-01';
const old = {
  'final-review-quiz': { selections: { [changed]: '1', [unchanged]: '1' }, results: { [changed]: 'ok', [unchanged]: 'ok' } },
  'grammar-day-4-quiz': { selections: { [grammarId]: '1' }, results: { [grammarId]: 'ok' } },
  'near-synonyms': { selections: { a: '1' }, results: { a: 'ok' } },
};
localStorage.setItem(STORAGE_KEY, JSON.stringify(old));
localStorage.setItem(KNOWN_KEY, JSON.stringify({ 'exam-final-review': { v1: true } }));
const before = localStorage.getItem(STORAGE_KEY);
assert.deepEqual(loadStudyProgress()['final-review-quiz'].selections, { [unchanged]: '1' });
assert.deepEqual(loadStudyProgress()['grammar-day-4-quiz'].selections, {});
assert.equal(topicCatalogProgress({ id: 'grammar-day-4-quiz', group: 'practice', count: 50 }).ratio, 0);
assert.equal(topicCatalogProgress({ id: 'final-review-quiz', group: 'practice', count: 43 }).ratio, 1/43);
assert.equal(localStorage.getItem(STORAGE_KEY), before, 'read must not write');
const hydrated = hydrateStudyProgress([{ id: grammarId, type: 'practice', choices: [{ key: '1' }, { key: '3' }], correct_answer: '3' }], loadStudyProgress()['grammar-day-4-quiz']);
assert.equal(hydrated.selections.size, 0);
saveStudyProgress('grammar-day-4-quiz', new Map([[grammarId, '3']]), new Map([[grammarId, 'ok']]));
assert.equal(loadStudyProgress()['grammar-day-4-quiz'].selections[grammarId], '3');
assert.equal(loadStudyProgress()['grammar-day-4-quiz'].contentRevision, 71);
assert.deepEqual(loadStudyProgress()['near-synonyms'], old['near-synonyms']);
assert.deepEqual(JSON.parse(localStorage.getItem(KNOWN_KEY)), { 'exam-final-review': { v1: true } });
console.log('test-release-71-progress-migration PASS');
