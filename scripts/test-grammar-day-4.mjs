import assert from 'assert';
import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const read = rel => fs.readFileSync(path.join(ROOT, rel), 'utf8');
const g = JSON.parse(read('study-data/grammar-day-4.json'));
const q = JSON.parse(read('study-data/grammar-day-4-quiz.json'));
const source = JSON.parse(read('scripts/data/grammar-day-4-source.json')).patterns;
const builder = read('scripts/build-grammar-day-4.py');
const study = read('study.js');

const KANJI = /[一-鿿々]/;
const PLACEHOLDER = /教材を参照|Xem thêm mẫu|needs_textbook|Ôn theo đề N3|Phù hợp mẫu ôn|Không khớp mẫu|Không phải đáp án|Đáp án biên soạn\.|TODO|placeholder/i;

const checkRuby = (text, segments, where) => {
  assert.ok(Array.isArray(segments) && segments.length, `${where}: thiếu ruby`);
  assert.equal(segments.map(s => s.text).join(''), text, `${where}: ruby không ghép đúng chuỗi`);
  for (const seg of segments) {
    assert.ok(seg.text.length, `${where}: segment rỗng`);
    if (KANJI.test(seg.text)) assert.ok(seg.reading && !KANJI.test(seg.reading), `${where}: kanji ${seg.text} thiếu reading`);
    if ('reading' in seg) assert.ok(KANJI.test(seg.text), `${where}: reading gắn vào segment không có kanji (${seg.text})`);
  }
};

// Builder: không còn đường fallback/fuzzy.
for (const banned of ['pick_textbook', 'load_corpus', '雨が降っている', '教材を参照', 'needs_textbook']) {
  assert.ok(!builder.includes(banned), `builder còn logic fallback/fuzzy: ${banned}`);
}

// Thẻ ngữ pháp.
assert.equal(g.items.length, source.length);
assert.equal(g.item_count, g.items.length);
assert.notEqual(g.review_status, 'verified', 'không tự đánh dấu verified');
const byId = new Map();
g.items.forEach((item, i) => {
  const src = source[i];
  const where = `mẫu ${i + 1}`;
  assert.equal(item.id, `grammar-day-4-${String(src.rank).padStart(2, '0')}`);
  assert.equal(item.source_pattern, src.pattern, `${where}: mapping rank → mẫu sai`);
  for (const key of ['pattern', 'meaning', 'structure', 'usage', 'example_jp', 'example_vi', 'distinction_vi', 'content_source', 'content_source_label']) {
    assert.ok(typeof item[key] === 'string' && item[key].trim(), `${where}: thiếu ${key}`);
    assert.ok(!PLACEHOLDER.test(item[key]), `${where}: ${key} chứa placeholder`);
  }
  checkRuby(item.pattern, item.pattern_ruby, `${where} pattern`);
  checkRuby(item.example_jp, item.example_ruby, `${where} example`);
  assert.ok(item.match_tokens.some(t => item.example_jp.includes(t)), `${where}: ví dụ không chứa mẫu`);
  // Thống kê từ Claude giữ nguyên định nghĩa/giá trị.
  // tested_exams được thêm bởi scripts/build-exam-sources.py; bốn số gốc phải giữ nguyên.
  const { tested_exams: _testedExams, ...baseStats } = item.exam_stats;
  assert.deepEqual(baseStats, {
    n_exams_tested_strict: src.n_exams_tested_strict,
    n_exams_tested: src.n_exams_tested,
    n_distractor: src.n_distractor,
    last_tested: src.last_tested,
  }, `${where}: exam_stats bị thay đổi`);
  assert.deepEqual(item.confusable_with, src.confusable_with || []);
  byId.set(item.id, item);
});
assert.equal(new Set(g.items.map(i => i.example_jp)).size, g.items.length, 'ví dụ trùng lặp');

// Trắc nghiệm.
assert.equal(q.items.length, g.items.length);
assert.equal(q.item_count, q.items.length);
const stems = new Set();
const positions = [];
for (const item of q.items) {
  const where = item.id;
  assert.equal(item.answer_source, 'ai_compiled');
  const card = byId.get(item.grammar_id);
  assert.ok(card, `${where}: grammar_id không khớp thẻ`);
  assert.equal(item.pattern_ref, card.source_pattern);
  assert.ok(!stems.has(item.stem_jp), `${where}: đề trùng lặp`);
  stems.add(item.stem_jp);
  assert.equal(item.stem_jp.split('（　）').length, 2, `${where}: cần đúng một chỗ trống`);
  checkRuby(item.stem_jp, item.stem_ruby, `${where} stem`);
  assert.ok(item.stem_gloss_vi && item.stem_gloss_vi.length > 10, `${where}: thiếu bản dịch`);
  assert.equal(item.choices.length, 4);
  assert.equal(new Set(item.choices.map(c => c.text_jp)).size, 4, `${where}: phương án trùng`);
  const correct = item.choices.filter(c => c.key === item.correct_answer);
  assert.equal(correct.length, 1, `${where}: cần đúng một đáp án`);
  assert.ok(card.match_tokens.some(t => correct[0].text_jp.includes(t)), `${where}: đáp án không kiểm tra mẫu ${card.source_pattern}`);
  assert.equal(item.choice_analyses.length, 4);
  const reasons = new Set();
  for (const row of item.choice_analyses) {
    assert.equal(row.status, row.key === item.correct_answer ? 'correct' : 'wrong');
    assert.equal(row.text_jp, item.choices.find(c => c.key === row.key).text_jp);
    assert.ok(row.reason_vi.length >= 20 && !PLACEHOLDER.test(row.reason_vi), `${where}: giải thích phương án ${row.key} quá chung`);
    reasons.add(row.reason_vi);
  }
  assert.equal(reasons.size, 4, `${where}: giải thích các phương án bị lặp`);
  positions.push(Number(item.correct_answer));
}
const counts = [1, 2, 3, 4].map(k => positions.filter(p => p === k).length);
for (const n of counts) assert.ok(n >= Math.floor(q.items.length / 4) - 3 && n <= Math.ceil(q.items.length / 4) + 3, `phân bố đáp án lệch: ${counts}`);
let run = 1;
for (let i = 1; i < positions.length; i++) {
  run = positions[i] === positions[i - 1] ? run + 1 : 1;
  assert.ok(run <= 3, 'đáp án cùng vị trí quá 3 câu liên tiếp');
}

// Dữ liệu công khai không chứa đường dẫn máy cá nhân.
for (const rel of ['study-data/grammar-day-4.json', 'study-data/grammar-day-4-quiz.json']) {
  assert.ok(!/\/Users\/|\/home\/|[A-Z]:\\\\/.test(read(rel)), `${rel}: chứa đường dẫn máy`);
}

assert.match(study, /grammar-day-4/);
console.log(`test-grammar-day-4 PASS (${g.items.length} mẫu, ${q.items.length} câu, vị trí đáp án ${counts.join('/')})`);

assert.ok(g.items[45].structure.includes('話させられる'));
assert.ok(g.items[5].structure.includes('買わせる'));

const { grammarExamStatsText } = await import('../study-render.js');
const info = grammarExamStatsText(g.items[0].exam_stats);
assert.equal(info.summary, 'Trọng điểm · Được hỏi trực tiếp trong 19 kỳ');
assert.ok(info.lines.some(x => x.includes('27/32')));
assert.ok(info.lines.some(x => x === 'Số lần xuất hiện trong phương án sai: 56'));
assert.ok(info.lines.some(x => x.includes('tháng 7/2026')));
assert.equal(grammarExamStatsText({}).summary, '');
assert.match(read('study-render.js'), /el\('details', '', 'grammar-exam-stats'\)/);
