import assert from 'assert';
import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const stats = JSON.parse(fs.readFileSync(path.join(ROOT, 'study-data/exam-stats-day-1-3.json'), 'utf8'));
const htmlk = fs.readFileSync(path.join(ROOT, 'exam-kanji-day-1-list.html'), 'utf8');
const htmlv = fs.readFileSync(path.join(ROOT, 'exam-vocab-day-2.html'), 'utf8');

assert.ok(stats.item_count >= 600);
assert.ok(stats.by_id['vocab-day-2-001']);
assert.ok(stats.by_id['kanji-day-1-list-001']);
assert.match(htmlk, /data-item-id="kanji-day-1-list-001"/);
assert.match(htmlk, /filter-chip.*trong-diem/);
assert.match(htmlv, /exam-prep-list-stats/);
assert.match(fs.readFileSync(path.join(ROOT, 'exam-kanji-day-1-list.js'), 'utf8'), /attachExamPrepStats/);
// Mỗi id phải tồn tại ở Ngày 1–3, mặt chữ khớp; không gộp từ khác cách đọc.
const day = {};
for (const [file, key] of [['kanji-day-1-list.json', 'reading'], ['vocab-day-2.json', 'reading'], ['synonym-day-3.json', 'lemma_reading']]) {
  for (const item of JSON.parse(fs.readFileSync(path.join(ROOT, 'study-data', file), 'utf8')).items) {
    day[item.id] = { jp: item.lemma_jp, reading: item[key] || item.reading };
  }
}
assert.equal(Object.keys(stats.by_id).length, stats.item_count);
const readingsBySurface = new Map();
for (const [id, meta] of Object.entries(stats.by_id)) {
  assert.ok(day[id], `${id}: không có trong Ngày 1–3`);
  assert.equal(meta.jp, day[id].jp, `${id}: mặt chữ không khớp`);
  const set = readingsBySurface.get(meta.jp) || new Set();
  set.add(day[id].reading);
  readingsBySurface.set(meta.jp, set);
  // Quan hệ giữa các số kỳ: kỳ hỏi trực tiếp / PA đúng / PA nhiễu ⊆ kỳ xuất hiện.
  for (const key of ['exams_tested_direct', 'exams_correct_option', 'exams_distractor']) {
    assert.ok(Number.isInteger(meta[key]) && meta[key] >= 0 && meta[key] <= meta.exams_appeared, `${id}: ${key} > exams_appeared`);
  }
  assert.ok(meta.exams_appeared >= 1 && meta.exams_appeared <= 32, `${id}: exams_appeared ngoài 1..32`);
  assert.equal(meta.trong_diem, meta.rank != null && meta.rank <= 300, `${id}: trong_diem sai quy tắc rank ≤ 300`);
  if (meta.last_exam) assert.match(meta.last_exam, /^20\d\d-T(07|12)$/, `${id}: last_exam sai định dạng`);
}
for (const [jp, readings] of readingsBySurface) {
  assert.equal(readings.size, 1, `${jp}: gộp thống kê cho nhiều cách đọc (${[...readings].join('/')})`);
}
console.log(`test-exam-stats-day-1-3 PASS (${stats.item_count} ids)`);
const { matchesExamFilter } = await import('../exam-prep-list-stats.js');
for (const mode of ['all','trong-diem','known','unknown']) {
  for (const priority of [true,false]) for (const known of [true,false]) {
    assert.equal(matchesExamFilter(mode, priority, known), mode === 'all' || (mode === 'trong-diem' && priority) || (mode === 'known' && known) || (mode === 'unknown' && !known));
  }
}
const sharedCss = fs.readFileSync(path.join(ROOT,'exam-prep-list-stats.css'),'utf8');
assert.match(sharedCss, /\.entry\[hidden\][^{]*\{\s*display:\s*none\s*!important/);
for (const [prefix,count] of [['kanji-day-1-list-',89],['vocab-day-2-',170],['synonym-day-3-',38]]) {
  assert.equal(Object.entries(stats.by_id).filter(([id,m])=>id.startsWith(prefix)&&matchesExamFilter('trong-diem',m.trong_diem,false)).length,count);
}

assert.match(sharedCss, /main \.entry \.xh\s*\{\s*display:\s*none\s*!important/);
assert.doesNotMatch(fs.readFileSync(path.join(ROOT,'exam-prep-list-stats.js'),'utf8'), /Chỉ số tài liệu ban đầu/);

const { examListStatsText } = await import('../exam-prep-list-stats.js');
const display = examListStatsText(stats.by_id['kanji-day-1-list-002']);
assert.equal(display.summary, 'Trọng điểm · Được hỏi trực tiếp trong 3 kỳ');
assert.ok(display.lines.includes('Số kỳ có từ xuất hiện: 9/32 kỳ'));
assert.ok(display.lines.includes('Kỳ gần nhất theo xếp hạng: tháng 12/2022'));
