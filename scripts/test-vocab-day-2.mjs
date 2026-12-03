import assert from 'assert';
import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const data = JSON.parse(fs.readFileSync(path.join(ROOT, 'study-data/vocab-day-2.json'), 'utf8'));
const html = fs.readFileSync(path.join(ROOT, 'exam-vocab-day-2.html'), 'utf8');
const study = fs.readFileSync(path.join(ROOT, 'study.js'), 'utf8');

assert.equal(data.item_count, 540);
assert.equal(data.items.length, 540);
assert.equal(data.items[0].stt, 1);
assert.equal(data.items[539].stt, 540);
assert.equal(data.items[369].lemma_jp, '建てる');
assert.equal(data.items[369].reading, 'たてる');
assert.equal(data.items[0].han_viet, 'Hy Vọng');
assert.equal(data.items[1].han_viet, 'Dẫn Thụ');
assert.equal(data.items[2].han_viet, 'Văn Cú');
const withHv = data.items.filter(item => item.han_viet).length;
assert.ok(withHv >= 490, `expected most entries to have HV, got ${withHv}`);
assert.equal((html.match(/class="entry"/g) || []).length, 540);
assert.ok((html.match(/class="hv"/g) || []).length >= 490);
assert.match(html, /Hán Việt · nghĩa tiếng Việt/);
assert.match(html, /Ngày 2 - Danh sách từ vựng/);
assert.match(html, /exam-vocab-day-2-quiz\.html/);
assert.doesNotMatch(html, /Trắc nghiệm ngày 2 sẽ bổ sung sau/);
assert.doesNotMatch(html, /Kanji ngày 2/);
assert.match(study, /id: 'vocab-day-2'/);
assert.match(study, /id: 'vocab-day-2-quiz'/);
assert.match(study, /exam-vocab-day-2\.html/);
assert.match(study, /exam-vocab-day-2-quiz\.html/);
assert.match(study, /Hán Việt, nghĩa Việt/);
assert.doesNotMatch(study, /comingSoon:\s*true/);
console.log(`test-vocab-day-2 PASS: 540 entries, ${withHv} with HV, day-2 list+quiz wiring`);

// Data regeneration must retain the page-specific layout and memory controls.
assert.match(html, /<link rel="stylesheet" href="[.]\/exam-vocab-day-2[.]css[?]v=\d+-plain-2">/);
assert.match(html, /<script type="module" src="[.]\/exam-vocab-day-2[.]js"><\/script>/);
const css = fs.readFileSync(path.join(ROOT, 'exam-vocab-day-2.css'), 'utf8');
assert.match(css, /repeat\(3, minmax\(0, 1fr\)\)/);
assert.match(css, /font-size: 28px/);
const pageScript = fs.readFileSync(path.join(ROOT, 'exam-vocab-day-2.js'), 'utf8');
assert.match(pageScript, /const topicId = 'exam-vocab-day-2'/);
assert.match(pageScript, /patchStudyKnown\(topicId, entry.id, input.checked\)/);
console.log('Day 2 review layout / known controls regression checks PASS');
