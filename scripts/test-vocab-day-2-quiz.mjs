import assert from 'assert';
import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';
import { answerKeys, hasAnswer, isCorrectAnswer } from '../study-session.js';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const read = rel => fs.readFileSync(path.join(ROOT, rel), 'utf8');
const data = JSON.parse(read('study-data/vocab-day-2-quiz.json'));
const html = read('exam-vocab-day-2-quiz.html');
const study = read('study.js');
const topics = JSON.parse(read('study-data/topics.json'));
const topic = topics.find(item => item.id === 'vocab-day-2-quiz');

assert.equal(data.item_count, 240);
assert.equal(data.items.length, 240);
assert.equal(topic.count, 240);
assert.equal(topic.path, './study-data/vocab-day-2-quiz.json');
assert.match(html, /Ngày 2 - Trắc nghiệm từ vựng/);
assert.equal((html.match(/class="question"/g) || []).length, 240);
assert.match(study, /href: '\.\/exam-vocab-day-2-quiz\.html'/);
assert.doesNotMatch(study, /id: 'vocab-day-2-quiz'[\s\S]{0,220}comingSoon:\s*true/);
assert.equal(data.items[0].correct_answer, '3');
assert.equal(data.items[0].choices[2].text_jp, 'うっかり');
assert.equal(data.items[0].subtype, 'vocab_mcq');
assert.match(html, /BIỆT BIỆT/);
assert.match(html, /lang="en">catalogue<\/span>/);
assert.ok(data.items[0].stem_jp.includes('（　）'));
assert.equal(data.items[0].stem_ruby.map(s => s.text).join(''), data.items[0].stem_jp);

for (const [index, item] of data.items.entries()) {
  assert.equal(item.id, `vocab-day-2-q-${String(index + 1).padStart(3, '0')}`);
  assert.equal(item.choices.length, 4);
  assert.ok(hasAnswer(item));
  assert.ok(isCorrectAnswer(item, item.correct_answer));
  assert.deepEqual(
    item.answer_details.map(row => row.key),
    answerKeys(item).filter(key => isCorrectAnswer(item, key)),
  );
  assert.equal(item.choice_analyses.length, 4);
  assert.ok(item.explanation.includes('Dịch: '));
}

const provisional = data.items.filter(item => item.needs_verify).map(item => item.question_number);
assert.ok(provisional.includes(68) && provisional.includes(231));
console.log(`test-vocab-day-2-quiz PASS: 240 questions, provisional ${provisional.join(',')}`);
