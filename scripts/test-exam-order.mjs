#!/usr/bin/env node
/** STT Order: unverified first, then newest exam first; labels newest-first; data files untouched. */
import assert from 'node:assert/strict';
import fs from 'node:fs';
import { orderIndexes, formatExamSources, examsNewestFirst } from '../exam-order-core.js';

assert.equal(formatExamSources(['2010-T07', '2021-T07']), 'N3: T7/2021, T7/2010');
assert.equal(formatExamSources(['2018-T07', '2020-T12', '2018-T12']), 'N3: T12/2020, T12/2018, T7/2018');
assert.equal(formatExamSources([]), '');
assert.deepEqual(examsNewestFirst(['x', '2011-T12', '2011-T07']), ['2011-T12', '2011-T07']);

// unknown first (stable), then newest-first; tie -> next exam, longer list first, then original position
const lists = [['2015-T07'], undefined, ['2026-T07'], [], ['2021-T07', '2010-T07'], ['2021-T07'], ['2025-T12'], ['2021-T07', '2010-T07']];
assert.deepEqual(orderIndexes(lists), [1, 3, 2, 6, 4, 7, 5, 0]);

// real data: order is a permutation, unknown block precedes, newest exam never increases afterwards
const doc = JSON.parse(fs.readFileSync(new URL('../study-data/exam-sources.json', import.meta.url), 'utf8'));
for (const [setId, byId] of Object.entries(doc.quiz)) {
  const ids = JSON.parse(fs.readFileSync(new URL(`../study-data/${setId}.json`, import.meta.url), 'utf8')).items.map(i => i.id);
  const order = orderIndexes(ids.map(id => byId[id]));
  assert.deepEqual([...order].sort((a, b) => a - b), ids.map((_, i) => i), setId);
  let seenKnown = false, last = '9999';
  for (const i of order) {
    const top = examsNewestFirst(byId[ids[i]])[0];
    if (!top) { assert.ok(!seenKnown, setId + ': unknown after known'); continue; }
    seenKnown = true;
    assert.ok(top <= last, setId + ': not newest-first'); last = top;
  }
}
// hidden source number is kept; data ids untouched
for (const page of ['exam-kanji-day-1-list', 'exam-vocab-day-2', 'exam-synonym-day-3', 'exam-kanji-day-1', 'exam-vocab-day-2-quiz', 'exam-usage-day-3', 'exam-synonym-day-3-quiz']) {
  assert.match(fs.readFileSync(new URL(`../${page}.html`, import.meta.url), 'utf8'), /exam-order\.js\?v=\d+/, page);
}
console.log('exam order test passed');
