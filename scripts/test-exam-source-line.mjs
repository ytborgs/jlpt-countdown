import assert from 'node:assert/strict';
import fs from 'node:fs';
import { examSourceLine, examLabelText, flattenSummaryDocument } from '../exam-quiz-summary-render.js';
const root = new URL('../', import.meta.url);
const rowsOf = id => flattenSummaryDocument(JSON.parse(fs.readFileSync(new URL('study-data/' + id + '.json', root), 'utf8')));
assert.equal(examLabelText('N3-07/2018'), 'tháng 7/2018');
assert.equal(examLabelText('N3-12/2020'), 'tháng 12/2020');
assert.equal(examLabelText('N3-05/2018'), '');
assert.equal(examLabelText(undefined), '');
// Only sets with verified per-question exam data get a line; every other set stays silent.
const catalog = JSON.parse(fs.readFileSync(new URL('study-data/quiz-summary-catalog.json', root), 'utf8'));
const withLine = [];
for (const set of catalog.sets) {
  const line = examSourceLine(flattenSummaryDocument(JSON.parse(fs.readFileSync(new URL(set.path.replace('./', ''), root), 'utf8'))));
  if (line) withLine.push(set.id);
}
assert.deepEqual(withLine.sort(), ['final-review-quiz', 'hard-quiz']);
const hard = examSourceLine(rowsOf('hard-quiz'));
assert(hard.startsWith('Câu lấy từ đề JLPT N3 các kỳ: 7/2010, 12/2011'), hard);
assert(!/không phải đề gốc/.test(hard));
const fin = examSourceLine(rowsOf('final-review-quiz'));
assert(/^Câu biên soạn, không phải đề gốc/.test(fin), fin);
assert.equal(rowsOf('hard-quiz')[0].label.includes('Đề JLPT N3 tháng 12/2011'), true);
console.log('exam source line ok');
