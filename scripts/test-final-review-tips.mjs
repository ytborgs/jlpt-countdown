import assert from 'node:assert/strict';
import fs from 'node:fs';
const root = new URL('../', import.meta.url);
const read = path => fs.readFileSync(new URL(path, root), 'utf8');
const release = read('release.js').match(/RELEASE = '(\d+)'/)[1];
const doc = JSON.parse(read('scripts/data/final-review-tips.json'));
const html = read('exam-final-review.html');
assert.equal(doc.answer_source, 'linguistic');
assert.notEqual(doc.review_status, 'verified');
assert.equal(doc.source_document.file_published, false);
assert.equal(doc.groups.length, 5);
const cards = doc.groups.flatMap(g => g.cards);
assert.equal(cards.length, 16);
assert.equal(new Set(cards.map(c => c.id)).size, cards.length);
for (const c of cards) {
  assert(c.title && c.summary);
  assert(c.source_pages.every(p => Number.isInteger(p) && p >= 1 && p <= 56));
  assert(html.includes(`id="${c.id}"`), c.id);
  for (const pair of c.signals || []) assert(pair.length === 2 && pair.every(Boolean));
  if (c.star) {
    const s = c.star;
    assert.equal((s.stem_jp.match(/＿＿|★/g) || []).length, 4);
    assert.deepEqual([...s.correct_order].sort(), s.choices.map(c => c.key).sort());
    assert.equal(s.correct_order[s.star_position - 1], s.correct_answer);
    const byKey = Object.fromEntries(s.choices.map(c => [c.key, c.text_jp]));
    assert(s.completed_jp.includes(s.correct_order.map(k => byKey[k]).join('')));
    assert.equal(s.correct_answer, '2');
  }
}
assert(html.includes('href="#sec-star-tips"'));
assert(html.includes('id="sec-star-tips"'));
assert.equal((html.match(/class="lesson-card review-tip-card"/g) || []).length, cards.length);
assert.equal(cards.filter(c => c.id.startsWith('tip-reading-') && ['action','reason','purpose','advice','change','main-point'].some(s => c.id.endsWith(s))).length, 6);
assert(!html.includes('giọng cao lên đa số là đồng ý'));
assert(!html.includes('thanh Hán–Việt để dự đoán'));
assert(html.includes(`exam-final-review.css?v=${release}-tips-1`));
assert(read('sw.js').includes('exam-final-review.css?v=${RELEASE}-tips-1'));
console.log('test-final-review-tips PASS: 5 groups, 16 cards, consistent star answer and preserved source status');
