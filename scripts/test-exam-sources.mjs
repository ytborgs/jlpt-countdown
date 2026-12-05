import assert from 'node:assert/strict';
import fs from 'node:fs';
import { examSourceLine, formatExamSources, flattenSummaryDocument } from '../exam-quiz-summary-render.js';
import { formatExamSources as formatList } from '../exam-prep-list-stats.js';
const root = new URL('../', import.meta.url);
const json = p => JSON.parse(fs.readFileSync(new URL(p, root), 'utf8'));
const src = json('study-data/exam-sources.json');
const catalog = json('study-data/quiz-summary-catalog.json');

// Formatting: one sitting, repeated sittings, malformed input.
assert.equal(formatExamSources(['2018-T07']), 'N3: T7/2018');
assert.equal(formatExamSources(['2018-T07', '2020-T12']), 'N3: T12/2020, T7/2018');
assert.equal(formatExamSources([]), '');
assert.equal(formatExamSources(['2018-T05', 'x']), '');
assert.equal(formatList(['2011-T12', '2012-T07']), formatExamSources(['2011-T12', '2012-T07']));
const review = fs.readFileSync(new URL('exam-review-header.js', root), 'utf8');
assert(review.includes("'T' + Number(m[2]) + '/' + m[1]"), 'static-page overlay uses the same T7/2018 format');

// Every recorded sitting is one of the 32 real exams, in chronological order.
const real = new Set();
for (let y = 2010; y <= 2026; y++) for (const t of ['07', '12']) {
  if ((y === 2020 && t === '07') || (y === 2026 && t === '12')) continue;
  real.add(`${y}-T${t}`);
}
assert.equal(real.size, 32);
const chrono = list => list.every((e, i) => !i || list[i - 1] < e);
const check = list => { assert(list.length > 0); for (const e of list) assert(real.has(e), e); assert(chrono(list), list.join()); };
const setIds = new Set(catalog.sets.map(s => s.id));
for (const [setId, items] of Object.entries(src.quiz)) {
  assert(setIds.has(setId), setId);
  assert(!/mock|final-review/.test(setId), 'simulated/compiled sets never get exam labels: ' + setId);
  const doc = json('study-data/' + setId + '.json');
  const ids = new Set(flattenSummaryDocument(doc).map(r => r.item.id));
  for (const [itemId, list] of Object.entries(items)) { assert(ids.has(itemId), itemId); check(list); }
}
for (const list of Object.values(src.lists)) check(list);
for (const [page, byNo] of Object.entries(src.pages)) for (const list of Object.values(byNo)) check(list);

// Static pages use the same data as the summary sets (positions 1..n follow item order).
const pageSet = { 'exam-kanji-day-1.html': 'kanji-day-1-quiz', 'exam-vocab-day-2-quiz.html': 'vocab-day-2-quiz', 'exam-synonym-day-3-quiz.html': 'synonym-day-3-quiz', 'exam-usage-day-3.html': 'usage-day-3-quiz' };
for (const [page, setId] of Object.entries(pageSet)) {
  const items = json('study-data/' + setId + '.json').items;
  const byNo = src.pages[page];
  assert(Object.keys(byNo).length > 100, page);
  for (const [no, list] of Object.entries(byNo)) assert.deepEqual(list, src.quiz[setId][items[Number(no) - 1].id]);
}
// Independent check: the synonym review page already groups questions by month; our matches must agree.
{
  const html = fs.readFileSync(new URL('exam-synonym-day-3-quiz.html', root), 'utf8');
  let cur = null; let agree = 0;
  for (const m of html.matchAll(/<h3 class="period">Tháng (\d+)\/(\d+)|<article id="s(\d+)"/g)) {
    if (m[1]) { cur = `${m[2]}-T${String(m[1]).padStart(2, '0')}`; continue; }
    const list = src.pages['exam-synonym-day-3-quiz.html'][m[3]];
    if (list) { assert(list.includes(cur), `s${m[3]} is under ${cur} but matched ${list}`); agree++; }
  }
  assert(agree > 140, 'synonym agreement ' + agree);
}
// The list lines agree with the existing per-item counts (exams_tested_direct).
for (const [id, st] of Object.entries(json('study-data/exam-stats-day-1-3.json').by_id)) {
  assert.equal((src.lists[id] || []).length, st.exams_tested_direct, id);
}
// Grammar Day 4: card statistics carry the same exams as the sources file.
for (const it of json('study-data/grammar-day-4.json').items) {
  assert.deepEqual(it.exam_stats.tested_exams, src.lists[it.id], it.id);
}

// Set-level lines: PDF-printed labels are no longer evidence; compiled sets say so.
const hard = flattenSummaryDocument(json('study-data/hard-quiz.json'));
assert(hard.every(r => !/N3-\d\d\/\d{4}/.test(r.label)), 'PDF exam_label must not be shown');
const line = examSourceLine(hard, src.quiz['hard-quiz']);
assert(/^Đối chiếu với đề thật 32 kỳ: \d+\/30 câu/.test(line), line);
assert.equal(examSourceLine(flattenSummaryDocument(json('study-data/dokkai-n3-long.json')), src.quiz['dokkai-n3-long'] || {}), '');
assert(/^Câu biên soạn, không phải đề gốc/.test(examSourceLine(flattenSummaryDocument(json('study-data/final-review-quiz.json')), {})));
console.log('exam sources ok');
