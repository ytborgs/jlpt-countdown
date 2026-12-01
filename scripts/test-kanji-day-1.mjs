import assert from 'node:assert/strict';
import fs from 'node:fs';
import { answerKeys, hasAnswer, isCorrectAnswer, buildPracticeSessionQueue } from '../study-session.js';
import { hydrateStudyProgress } from '../study-storage.js';

const read = file => JSON.parse(fs.readFileSync(new URL('../study-data/' + file, import.meta.url), 'utf8'));
const data = read('kanji-day-1-quiz.json');
const topic = read('topics.json').find(item => item.id === 'kanji-day-1-quiz');
assert.equal(topic.count, 215);
assert.equal(data.items.length, 215);
assert.equal(new Set(data.items.map(item => item.id)).size, 215);
assert.equal(data.items[0].choices[0].text_jp, 'なみだ');
assert.equal(data.items[0].correct_answer, '1');
assert.equal(data.items[0].subtype, 'kanji_reading_mcq');
assert.deepEqual(data.items[0].answer_details[0], {
  key: '1', kanji_jp: '涙', reading: 'なみだ', han_viet: 'Lệ', meaning_vi: 'nước mắt',
});
assert.equal(data.items[12].target, 'けむり');
assert.equal(data.items[12].choices[0].text_jp, '煙');
assert.equal(data.items[12].subtype, 'kanji_writing_mcq');

const duplicates = new Map([[39, ['2', '4']], [49, ['1', '2']], [115, ['2', '3']],
  [120, ['1', '3']], [176, ['1', '3']]]);
assert.equal(data.items.filter(item => item.correct_answers).length, 5);
for (const [index, item] of data.items.entries()) {
  assert.equal(item.id, `kanji-day-1-q-${String(index + 1).padStart(3, '0')}`);
  assert.equal(item.choices.length, 4);
  assert.equal(item.stem_ruby.map(segment => segment.text).join(''), item.stem_jp);
  assert(item.target && item.stem_jp.includes(item.target));
  assert.equal(item.answer_source, 'provided_html_annotation');
  assert.equal(item.choice_analyses.length, 4);
  assert.deepEqual(item.answer_details.map(row => row.key), answerKeys(item));
  for (const row of item.answer_details) {
    assert(row.kanji_jp && row.reading && row.han_viet && row.meaning_vi, 'complete source answer facts');
  }
  assert(item.explanation.includes('Dịch: '));
  assert(hasAnswer(item));
  if (duplicates.has(index + 1)) assert.deepEqual(item.correct_answers, duplicates.get(index + 1));
  for (const choice of item.choices) {
    // No dictionary glosses or source answer ticks may appear on choice faces.
    assert(!/[·✓]/.test(choice.text_jp));
    if (item.subtype === 'kanji_reading_mcq') assert(!/[\u3400-\u9fff]/u.test(choice.text_jp));
    const expected = answerKeys(item).includes(choice.key);
    assert.equal(isCorrectAnswer(item, choice.key), expected);
    const restored = hydrateStudyProgress([item], { selections: { [item.id]: choice.key },
      results: { [item.id]: expected ? 'wrong' : 'ok' } });
    assert.equal(restored.results.get(item.id), expected ? 'ok' : 'wrong', 'rehydration recomputes all equivalent keys');
    assert.equal(item.choice_analyses.find(row => row.key === choice.key).status, expected ? 'correct' : 'wrong');
  }
}
assert(read('hard-quiz.json').items.every(item => !hasAnswer(item)), 'hard quiz stays ungraded');
const duplicate = data.items[38];
const saved = hydrateStudyProgress(data.items, { selections: { [duplicate.id]: '4' } });
assert.equal(saved.results.get(duplicate.id), 'ok');
assert(!buildPracticeSessionQueue(data.items, saved.selections, saved.results, items => items,
  { filterMode: 'todo' }).some(item => item.id === duplicate.id));
console.log('test-kanji-day-1 PASS: 215 questions, kana/kanji faces, five equivalent-answer pairs, progress restoration');
