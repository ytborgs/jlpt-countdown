import assert from 'assert';
import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';
import { isEntryKnown, parseSyncTargets, setEntryKnown } from '../exam-final-review-sync.js';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const read = rel => fs.readFileSync(path.join(ROOT, rel), 'utf8');
const data = JSON.parse(read('study-data/final-review-quiz.json'));
const compiled = JSON.parse(read('scripts/data/final-review-compiled.json'));
const html = read('exam-final-review.html');
const js = read('exam-final-review.js');
const study = read('study.js');
const bundle = JSON.parse(read('scripts/data/final-review-bundle.json'));

const KANJI = /[一-鿿々]/;
const GENERIC = /^(Không phải đáp án\.?|Đáp án biên soạn\.?|Phù hợp mẫu ôn\.?)$/;

// ---- 43 câu biên soạn ----
assert.equal(data.item_count, data.items.length);
assert.equal(data.items.length, compiled.items.length, 'không bỏ/thêm câu ngoài dữ liệu gốc');
assert.deepEqual(data.items.map(i => i.id), compiled.items.map(i => i.id), 'giữ nguyên ID cũ');
assert.notEqual(data.review_status, 'verified', 'không tự đánh dấu verified');
const compiledById = new Map(compiled.items.map(i => [i.id, i]));
const stems = new Set();
const knowledge = new Map();
const positions = [];
for (const item of data.items) {
  const where = item.id;
  const orig = compiledById.get(item.id);
  assert.equal(item.answer_source, 'ai_compiled');
  assert.equal(item.content_origin, 'compiled_practice');
  assert.equal(item.subtype, orig.subtype, `${where}: đổi subtype`);
  assert.ok(!stems.has(item.stem_jp), `${where}: đề trùng`);
  stems.add(item.stem_jp);
  // Không đăng nguyên văn đề: câu loại A/B phải được viết lại.
  if (/^[AB]_/.test(item.reuse_type)) {
    assert.ok(item.stem_rewritten, `${where}: câu ${item.reuse_type} chưa viết lại`);
    assert.notEqual(item.stem_jp, orig.stem_jp, `${where}: vẫn dùng nguyên văn đề`);
  }
  // Ruby: ghép đúng chuỗi, kanji có reading — trừ mục tiêu câu Kanji (không lộ đáp án).
  const ruby = item.stem_ruby;
  assert.equal(ruby.map(s => s.text).join(''), item.stem_jp, `${where}: ruby không ghép đúng`);
  const isKanjiQ = /^kanji_/.test(item.subtype);
  const targetStart = item.stem_jp.indexOf(item.target);
  let offset = 0;
  for (const seg of ruby) {
    const from = offset;
    offset += seg.text.length;
    const inTarget = targetStart >= 0 && from < targetStart + item.target.length && offset > targetStart;
    if (isKanjiQ && inTarget) {
      assert.ok(!seg.reading, `${where}: furigana làm lộ đáp án ở mục tiêu`);
      continue;
    }
    if (KANJI.test(seg.text)) assert.ok(seg.reading && !KANJI.test(seg.reading), `${where}: ${seg.text} thiếu reading`);
  }
  assert.ok(ruby.some(s => s.reading) || !KANJI.test(item.stem_jp.replace(item.target, '')), `${where}: không có furigana thực`);
  if (item.subtype === 'kanji_reading_mcq') {
    const answer = item.choices.find(c => c.key === item.correct_answer).text_jp;
    assert.ok(!ruby.some(s => s.reading === answer), `${where}: reading đáp án xuất hiện trong đề`);
  }
  // Phương án + giải thích cụ thể.
  assert.equal(item.choices.length, 4);
  assert.equal(new Set(item.choices.map(c => c.text_jp)).size, 4);
  assert.equal(item.choice_analyses.filter(r => r.status === 'correct').length, 1);
  assert.equal(new Set(item.choice_analyses.map(r => r.reason_vi)).size, 4, `${where}: giải thích lặp`);
  for (const row of item.choice_analyses) {
    assert.ok(row.reason_vi.length >= 15 && !GENERIC.test(row.reason_vi.trim()), `${where}: giải thích PA ${row.key} quá chung`);
  }
  assert.ok(item.stem_gloss_vi && item.stem_gloss_vi.length > 8, `${where}: thiếu dịch`);
  // Câu trùng kiến thức (cùng mục tiêu + cùng bộ PA) chỉ được phép khi khai báo rõ.
  const sig = item.target + '|' + item.choices.map(c => c.text_jp).sort().join('/');
  if (knowledge.has(sig)) assert.equal(item.duplicate_of, knowledge.get(sig), `${where}: trùng kiến thức với ${knowledge.get(sig)} mà không khai báo`);
  else knowledge.set(sig, item.id);
  positions.push(item.correct_answer);
}
for (const key of ['1', '2', '3', '4']) {
  const n = positions.filter(p => p === key).length;
  assert.ok(n >= 7, `phân bố đáp án lệch: vị trí ${key} chỉ có ${n}`);
}

// ---- Câu sắp xếp ★ ----
const stars = data.items.filter(i => i.subtype === 'star_rearrange');
assert.ok(stars.length >= 1);
for (const star of stars) {
  assert.equal((star.stem_jp.match(/＿＿|★/g) || []).length, 4, `${star.id}: cần đúng 4 ô (3 ＿＿ + ★)`);
  assert.equal([...star.correct_order].sort().join(), '1,2,3,4');
  assert.equal(star.correct_order[star.star_position - 1], star.correct_answer);
  const byKey = Object.fromEntries(star.choices.map(c => [c.key, c.text_jp]));
  const filled = star.correct_order.map(k => byKey[k]).join('');
  assert.ok(star.completed_jp.includes(filled), `${star.id}: completed_jp không khớp thứ tự`);
  assert.equal(star.completed_ruby.map(s => s.text).join(''), star.completed_jp);
  assert.ok(star.grammar_points.every(p => p.pattern && p.meaning), `${star.id}: grammar_points thiếu nghĩa`);
}

// ---- Đồng bộ Đã nhớ hai chiều ----
const store = {};
const patch = (topic, id, on) => { store[topic] = { ...(store[topic] || {}) }; if (on) store[topic][id] = true; else delete store[topic][id]; };
const targets = parseSyncTargets(JSON.stringify([{ topic: 'exam-vocab-day-2', entry: 'c2', id: 'vocab-day-2-002' }]));
assert.equal(targets.length, 1);
assert.deepEqual(parseSyncTargets('not json'), []);
// Đã nhớ ở Ngày 2 từ trước → Tổng ôn đọc được, không cần đánh dấu lại.
patch('exam-vocab-day-2', 'c2', true);
assert.equal(isEntryKnown(store, 'exam-final-review', 'v6', targets), true);
// Bỏ đánh dấu ở Ngày 2 → Tổng ôn bỏ theo (dù khóa cũ của Tổng ôn còn true).
store['exam-final-review'] = { v6: true };
patch('exam-vocab-day-2', 'c2', false);
assert.equal(isEntryKnown(store, 'exam-final-review', 'v6', targets), false);
// Đánh dấu ở Tổng ôn → ghi cả Ngày 2; bỏ đánh dấu → xoá cả hai.
setEntryKnown(patch, 'exam-final-review', 'v6', targets, true);
assert.equal(store['exam-vocab-day-2'].c2, true);
assert.equal(store['exam-final-review'].v6, true);
setEntryKnown(patch, 'exam-final-review', 'v6', targets, false);
assert.ok(!store['exam-vocab-day-2'].c2 && !store['exam-final-review'].v6);
// Mục chưa có mapping dùng khóa riêng.
patch('exam-final-review', 'v1', true);
assert.equal(isEntryKnown(store, 'exam-final-review', 'v1', []), true);
// Mỗi sync target phải trỏ tới entry thật trong trang Ngày 1–3.
const pageOf = { 'exam-vocab-day-2': 'exam-vocab-day-2.html', 'exam-kanji-day-1-list': 'exam-kanji-day-1-list.html', 'exam-synonym-day-3': 'exam-synonym-day-3.html' };
const pages = Object.fromEntries(Object.entries(pageOf).map(([t, f]) => [t, read(f)]));
for (const row of [...bundle.top100, ...bundle.top300_verified]) {
  for (const t of row.sync_targets || []) {
    assert.ok(pages[t.topic], `topic đồng bộ lạ: ${t.topic}`);
    assert.ok(pages[t.topic].includes(`id="${t.entry}"`), `${row.jp}: không có entry ${t.topic}#${t.entry}`);
  }
}
assert.match(js, /isEntryKnown/);
assert.match(js, /setEntryKnown/);

// ---- Bộ lọc & số lượng động ----
const top100 = bundle.top100;
const missing = top100.filter(r => r.missing_from_day).length;
const unsynced = top100.filter(r => !(r.sync_targets || []).length).length;
assert.equal(missing, bundle.top100_missing_count);
assert.ok(unsynced >= missing, 'nhóm chưa đồng bộ phải bao gồm nhóm thiếu');
assert.ok(html.includes(`data-filter="missing">Thiếu ở Ngày 1–3 (${missing})`));
assert.ok(html.includes(`Chưa đồng bộ (${unsynced})`));
assert.ok(html.includes(`Top 101–300 đã kiểm chứng (${bundle.top300_verified.length})`));
assert.ok(!/data-filter="new"|>Mới \(/.test(html), 'không gọi chung là "Mới"');
assert.equal((html.match(/data-missing="1"/g) || []).length, missing);
assert.equal((html.match(/data-section="top100"[^>]*data-unsynced="1"/g) || []).length, unsynced);
assert.equal((html.match(/data-section="top300"/g) || []).length, bundle.top300_verified.length);
assert.ok(!/\b(25|35|43|100|144)\b/.test(js.replace(/Top 100/g, '')), 'JS không hardcode số lượng');
assert.ok(html.includes(`${data.items.length} câu luyện`));

// ---- Dữ liệu công khai ----
for (const rel of ['study-data/final-review-quiz.json', 'exam-final-review.html']) {
  assert.ok(!/\/Users\/|\/home\/[a-z]|[A-Z]:\\\\/.test(read(rel)), `${rel}: chứa đường dẫn máy`);
}

assert.match(study, /id: 'final-review'/);
assert.match(study, /final-review-quiz/);
assert.equal(bundle.top100.length, 100);
console.log(`test-final-review PASS (${data.items.length} câu, thiếu ${missing}, chưa đồng bộ ${unsynced}, top300 ${bundle.top300_verified.length})`);

// Catalog ordering: final review first, then Day 1–4; no link or ID changes.
const prepBlock = study.split('export const EXAM_PREP_MATERIALS = [')[1].split('const EXAM_PREP_QUIZ_LINKS')[0];
assert.deepEqual([...prepBlock.matchAll(/id: '([^']+)'/g)].map(m => m[1]), ["final-review","final-review-quiz","kanji-day-1-list","kanji-day-1","vocab-day-2","vocab-day-2-quiz","synonym-day-3","synonym-day-3-quiz","usage-day-3","grammar-day-4","grammar-day-4-quiz"]);
console.log('test-exam-prep-order PASS');

assert.ok(html.indexOf('id="sec-top100"') < html.indexOf('id="sec-reuse"'));
assert.ok(html.includes('0. Kế hoạch giữ điểm sát ngày thi'));
assert.ok(!/A_trung_nguyen_van|B_cung_cau_doi_PA|C_cung_tu_va_bo_PA_cau_moi/.test(html));
assert.equal((html.match(/Xem ví dụ và giải thích/g) || []).length, data.items.length);

const presentation = read('study-render.js');
assert.ok(presentation.includes('learningExplanation'));
assert.ok(presentation.includes('item.content_source_label && !examPrepItem(item)'));

const prepPage = read('exam-prep.html');
assert.equal((prepPage.match(/class="row" href=/g)||[]).length,11+3+1+JSON.parse(read('study-data/quiz-summary-catalog.json')).sets.length+(JSON.parse(read('study-data/quiz-summary-catalog.json')).reference_lists || []).length); // Existing practice links + read-only catalog
assert.ok(prepPage.indexOf('Thi mô phỏng JLPT N3') < prepPage.indexOf('Tổng ôn</h2>'), 'mock group comes first');
for (const href of ['./mock.html?set=mock-n3-01','./mock.html?set=mini-mock-n3-01','./mock-listening.html']) assert.ok(prepPage.includes(`href="${href}"`), href);
for(const m of prepBlock.matchAll(/href: '([^']+)'/g)) assert.ok(prepPage.includes(`href="${m[1]}"`));
assert.ok(read('settings.html').includes('href="./exam-prep.html"'));
assert.ok(read('sw.js').includes("'./exam-prep.html'"));
assert.ok(!study.includes('filterStudy(EXAM_PREP_MATERIALS, search.value)'));

assert.equal((html.match(/class="lesson-card"/g)||[]).length,20);
assert.ok(html.includes('id="sec-listening"'));
assert.ok(html.includes('料理の味がいいから。'));
assert.ok(!html.includes('7. Cách ôn'));

const rubyEntries = [...html.matchAll(/<span class="lemma-words"><ruby lang="ja">([^<]+)<rt>[^<]+<\/rt><\/ruby><span class="lemma-plain" lang="ja" aria-hidden="true">([^<]+)<\/span>/g)];
assert.ok(rubyEntries.length >= 100);
for (const m of rubyEntries) assert.equal(m[1],m[2]);
assert.doesNotMatch(html, /<span class="lemma-words"><ruby lang="ja">[^<]+<rt>[^<]+<\/rt><\/ruby><span class=reading>/);
assert.match(read('exam-final-review.css'), /\.entry \.lemma-words \{ font-size:28px; \}/);

const { quickExplanation } = await import('../study-render.js');
assert.equal(quickExplanation(data.items[0]), data.items[0].choice_analyses.find(r=>r.status==='correct').reason_vi);
for(const name of ['final-review-quiz','grammar-day-4-quiz','kanji-day-1-quiz','vocab-day-2-quiz','synonym-day-3-quiz','usage-day-3-quiz']) {
  for(const item of JSON.parse(read('study-data/'+name+'.json')).items) {
    assert.doesNotMatch(quickExplanation(item), /^(?:Câu luyện(?: tập)? biên soạn|Tham chiếu lịch sử|Nguồn đáp án)/i, item.id);
  }
}
