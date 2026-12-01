import assert from 'assert';
import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const data = JSON.parse(fs.readFileSync(path.join(ROOT, 'study-data/vocab-day-2.json'), 'utf8'));
const html = fs.readFileSync(path.join(ROOT, 'exam-vocab-day-2.html'), 'utf8');
const study = fs.readFileSync(path.join(ROOT, 'study.js'), 'utf8');

assert.equal(data.item_count, 540);
assert.equal(data.items.length, 540);
assert.equal(data.items[0].stt, 1);
assert.equal(data.items[539].stt, 540);
assert.equal(data.items[369].lemma_jp, '建てる');
assert.equal(data.items[369].reading, 'たてる');
assert.equal((html.match(/class="entry"/g) || []).length, 540);
assert.match(html, /Ngày 2 - Danh sách từ vựng/);
assert.match(html, /Trắc nghiệm ngày 2 sẽ bổ sung sau/);
assert.doesNotMatch(html, /Kanji ngày 2/);
assert.match(study, /id: 'vocab-day-2'/);
assert.match(study, /id: 'vocab-day-2-quiz'/);
assert.match(study, /comingSoon: true/);
assert.match(study, /exam-vocab-day-2\.html/);
assert.match(study, /Ngày 2 - Danh sách từ vựng/);
assert.match(study, /Ngày 2 - Trắc nghiệm từ vựng/);
console.log('test-vocab-day-2 PASS: 540 entries + day-2 list/quiz catalog wiring');
