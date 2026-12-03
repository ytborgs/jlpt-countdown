import assert from 'assert';
import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const data = JSON.parse(fs.readFileSync(path.join(ROOT, 'study-data/final-review-quiz.json'), 'utf8'));
const html = fs.readFileSync(path.join(ROOT, 'exam-final-review.html'), 'utf8');
const js = fs.readFileSync(path.join(ROOT, 'exam-final-review.js'), 'utf8');
const study = fs.readFileSync(path.join(ROOT, 'study.js'), 'utf8');
const bundle = JSON.parse(fs.readFileSync(path.join(ROOT, 'scripts/data/final-review-bundle.json'), 'utf8'));

assert.equal(data.item_count, 43);
assert.equal(data.items.length, 43);
assert.equal(data.items[0].answer_source, 'ai_compiled');
assert.ok(data.items.every(i => i.content_origin === 'compiled_practice'));
assert.ok(data.items.every(i => !String(i.answer_source).includes('official')));
assert.match(html, /Tổng ôn trước giờ thi/);
assert.match(html, /data-filter="new"/);
assert.match(html, /sec-top100/);
assert.match(js, /topicId = 'exam-final-review'/);
assert.match(js, /patchStudyKnown/);
assert.match(study, /id: 'final-review'/);
assert.match(study, /final-review-quiz/);
assert.equal(bundle.top100.length, 100);
assert.equal(bundle.top100_missing_count, 25);
console.log('test-final-review PASS');