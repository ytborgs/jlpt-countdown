import assert from 'assert';
import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const read = rel => fs.readFileSync(path.join(ROOT, rel), 'utf8');

const usage = JSON.parse(read('study-data/usage-day-3-quiz.json'));
const synonym = JSON.parse(read('study-data/synonym-day-3-quiz.json'));
const topics = JSON.parse(read('study-data/topics.json'));
const study = read('study.js');
const sw = read('sw.js');

assert.equal(usage.item_count, 140);
assert.equal(usage.items.length, 140);
assert.equal(usage.needs_verify_count, 0);
assert.equal(usage.items[0].correct_answer, '4');
assert.equal(usage.items[0].stem_jp, '看板');
assert.equal(usage.items[0].answer_details[0].han_viet, 'KHÁN BẢN');

assert.equal(synonym.item_count, 150);
assert.equal(synonym.items.length, 150);
assert.equal(synonym.needs_verify_count, 2);
assert.equal(synonym.items[0].correct_answer, '2');
assert.equal(synonym.items[15].correct_answer, null);
assert.equal(synonym.items[15].needs_verify, true);
assert.equal(synonym.items[103].correct_answer, null);

for (const id of ['usage-day-3-quiz', 'synonym-day-3-quiz']) {
  assert.ok(topics.some(topic => topic.id === id && topic.gradable === true));
}
assert.match(study, /id: 'usage-day-3'/);
assert.match(study, /id: 'synonym-day-3-quiz'/);
assert.match(study, /exam-usage-day-3\.html/);
assert.match(study, /exam-synonym-day-3-quiz\.html/);
assert.match(study, /usage-day-3-quiz/);
assert.match(sw, /exam-usage-day-3\.html/);
assert.match(sw, /exam-synonym-day-3-quiz\.html/);
assert.match(sw, /usage-day-3-quiz\.json/);
assert.match(sw, /synonym-day-3-quiz\.json/);

const usageHtml = read('exam-usage-day-3.html');
const synonymHtml = read('exam-synonym-day-3-quiz.html');
assert.match(usageHtml, /Ngày 3 - Cách dùng đúng của từ/);
assert.match(usageHtml, /study\.html#usage-day-3-quiz/);
assert.match(synonymHtml, /Ngày 3 - Trắc nghiệm đồng nghĩa/);
assert.match(synonymHtml, /study\.html#synonym-day-3-quiz/);
assert.doesNotMatch(usageHtml, /Vô Diện|VÔ DIỆN|tranvantien|CloudDocs/);
assert.doesNotMatch(synonymHtml, /Vô Diện|VÔ DIỆN|tranvantien|CloudDocs/);
assert.equal((usageHtml.match(/<article id="u\d+"/g) || []).length, 140);
assert.equal((synonymHtml.match(/<article id="s\d+"/g) || []).length, 150);

console.log('test-day-3-mcq PASS: usage 140 + synonym 150');
