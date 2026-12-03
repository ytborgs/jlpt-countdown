import assert from 'assert';
import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const stats = JSON.parse(fs.readFileSync(path.join(ROOT, 'study-data/exam-stats-day-1-3.json'), 'utf8'));
const htmlk = fs.readFileSync(path.join(ROOT, 'exam-kanji-day-1-list.html'), 'utf8');
const htmlv = fs.readFileSync(path.join(ROOT, 'exam-vocab-day-2.html'), 'utf8');

assert.ok(stats.item_count >= 600);
assert.ok(stats.by_id['vocab-day-2-001']);
assert.ok(stats.by_id['kanji-day-1-list-001']);
assert.match(htmlk, /data-item-id="kanji-day-1-list-001"/);
assert.match(htmlk, /filter-chip.*trong-diem/);
assert.match(htmlv, /exam-prep-list-stats/);
assert.match(fs.readFileSync(path.join(ROOT, 'exam-kanji-day-1-list.js'), 'utf8'), /attachExamPrepStats/);
console.log(`test-exam-stats-day-1-3 PASS (${stats.item_count} ids)`);