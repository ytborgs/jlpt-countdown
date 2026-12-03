import assert from 'assert';
import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const g = JSON.parse(fs.readFileSync(path.join(ROOT, 'study-data/grammar-day-4.json'), 'utf8'));
const q = JSON.parse(fs.readFileSync(path.join(ROOT, 'study-data/grammar-day-4-quiz.json'), 'utf8'));
const study = fs.readFileSync(path.join(ROOT, 'study.js'), 'utf8');

assert.equal(g.item_count, 50);
assert.equal(g.items.length, 50);
assert.ok(g.items[0].exam_stats);
assert.equal(q.items.length, 50);
assert.equal(q.items[0].answer_source, 'ai_compiled');
assert.match(study, /grammar-day-4/);
console.log('test-grammar-day-4 PASS');