#!/usr/bin/env node
/** Auto-next after a correct answer covers exactly the practice sets linked from exam-prep (study.html), not mocks. */
import assert from 'node:assert/strict';
import fs from 'node:fs';
const root = new URL('../', import.meta.url);
const src = fs.readFileSync(new URL('study.js', root), 'utf8');
const ids = [...src.match(/AUTO_NEXT_TOPIC_IDS = new Set\(\[([^\]]*)\]/)[1].matchAll(/'([^']+)'/g)].map(m => m[1]).sort();
const catalog = JSON.parse(fs.readFileSync(new URL('study-data/quiz-summary-catalog.json', root), 'utf8'));
const expected = [...catalog.sets, ...(catalog.reference_lists || [])]
  .filter(s => /^\.\/study\.html#/.test(s.practice_url || '')).map(s => s.id).sort();
assert.deepEqual(ids, expected);
assert.match(src, /AUTO_NEXT_SECONDS = 5/);
console.log('auto-next topics test passed (' + ids.length + ' sets)');
