/** Ngày 4b: đối chiếu 75 cấu trúc với Ngày 4 — số lượng, liên kết, ruby, không lộ nguồn. */
import assert from 'assert';
import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const read = f => fs.readFileSync(path.join(ROOT, f), 'utf8');
const doc = JSON.parse(read('study-data/grammar-75-crosscheck.json'));
const day4 = JSON.parse(read('study-data/grammar-day-4.json'));
const day4Ids = new Map(day4.items.map(i => [i.id, i.pattern]));

assert.equal(doc.item_count, 75);
assert.equal(doc.items.length, 75);
assert.deepEqual(doc.items.map(i => i.no), Array.from({ length: 75 }, (_, i) => i + 1));
assert.equal(doc.covered_count + doc.extra_count, 75);
assert.equal(doc.items.filter(i => i.status === 'covered').length, doc.covered_count);
assert.equal(doc.items.filter(i => i.status === 'extra').length, doc.extra_count);
assert.equal(day4.item_count, 50, 'Day 4 stays a 50-pattern list');
assert.equal(doc.review_status, 'ai_compiled_pending_human');

const ruby = (t, r, w) => { if (r && r.length) assert.equal(r.map(s => s.t).join(''), t, `ruby mismatch ${w}`); };
for (const it of doc.items) {
  assert.ok(it.pattern, `no ${it.no}`);
  ruby(it.pattern, it.pattern_ruby, `${it.no} pattern`);
  if (it.status === 'covered') {
    assert.ok(day4Ids.has(it.day4_id), `no ${it.no}: unknown Day 4 id ${it.day4_id}`);
    assert.equal(day4Ids.get(it.day4_id), it.day4_pattern, `no ${it.no}: Day 4 pattern name drifted`);
  } else {
    assert.equal(it.status, 'extra');
    for (const k of ['meaning_vi', 'example_jp', 'example_vi', 'note_vi']) assert.ok(it[k], `no ${it.no} missing ${k}`);
    ruby(it.example_jp, it.example_ruby, `${it.no} example`);
    if (it.evidence) {
      assert.ok(Number.isInteger(it.evidence.n_exams_answer) && Number.isInteger(it.evidence.n_exams_answer_or_distractor));
      assert.ok(it.evidence.n_exams_answer <= it.evidence.n_exams_answer_or_distractor);
      assert.ok(it.evidence.n_exams_answer_or_distractor <= 32);
    }
  }
}
assert.equal(new Set(doc.items.filter(i => i.status === 'extra').map(i => i.example_jp)).size, doc.extra_count, 'duplicate examples');
const text = read('study-data/grammar-75-crosscheck.json') + read('grammar-75.js') + read('grammar-75.html');
assert.ok(!/Vô Diện|Vo Dien|livestream|Trung tâm tiếng Nhật/i.test(text), 'source organisation must not be named');
assert.ok(!/\/Users\//.test(text));
const src = read('grammar-75.js');
assert.ok(!/chưa có bằng chứng thi|Không có dòng tương ứng/.test(src), 'no placeholder text for missing statistics');
assert.ok(!/href: '\.\/study\.html#grammar-day-4'/.test(src), 'covered items show Day 4 content inline, not a link');
assert.ok(src.includes('grammar-day-4.json'));
assert.equal((src.match(/\bel\.append\(/g) || []).length, 1, 'native append() renders null as the text "null"; use put()');
assert.ok(/kids\.filter\(Boolean\)/.test(src));
const prep = read('exam-prep.html');
assert.ok(prep.includes('href="./grammar-75.html"'));
assert.ok(prep.indexOf('grammar-day-4-quiz') < prep.indexOf('grammar-75.html'), 'Day 4b follows the Day 4 quiz');
assert.ok(!read('study-data/topics.json').includes('grammar-75'), 'not a practice topic');
console.log(`test-grammar-75 PASS (${doc.covered_count} covered, ${doc.extra_count} extra)`);
