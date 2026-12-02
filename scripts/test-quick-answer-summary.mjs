/** Data contract for quick answer reveal after selecting a choice. */
import assert from 'assert';
import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const read = rel => fs.readFileSync(path.join(ROOT, rel), 'utf8');
const data = JSON.parse(read('study-data/vocab-day-2-quiz.json'));
const render = read('study-render.js');

assert.match(render, /export function createAnswerSummary/);
assert.match(render, /export function sentenceGloss/);
assert.match(render, /export function quickExplanation/);
assert.match(render, /study-answer-extra/);
assert.match(render, /Chính xác\./);
assert.match(render, /Xem giải thích/);

const item = data.items[0];
assert.equal(item.correct_answer, '3');
assert.equal(item.stem_gloss_vi, 'Vì đang vội nên tôi lỡ lên nhầm xe buýt.');
assert.deepEqual(item.source_notes, ['Việc lên nhầm xe là một sơ suất do vội.']);
assert.equal(item.answer_details[0].meaning_vi, 'lỡ, do sơ ý');

const withEn = data.items.find(row => (row.answer_details || []).some(d => d.meaning_en));
assert.ok(withEn, 'expected at least one answer_details.meaning_en');
assert.ok(withEn.stem_gloss_vi);

const missingGloss = data.items.filter(row => !row.stem_gloss_vi).map(row => row.question_number);
assert.equal(missingGloss.length, 0, `missing stem_gloss_vi: ${missingGloss.slice(0, 8)}`);

console.log('test-quick-answer-summary PASS');
