import assert from 'assert';
import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const data = JSON.parse(fs.readFileSync(path.join(ROOT, 'study-data/kanji-day-1-list.json'), 'utf8'));
const html = fs.readFileSync(path.join(ROOT, 'exam-kanji-day-1-list.html'), 'utf8');
const quizHtml = fs.readFileSync(path.join(ROOT, 'exam-kanji-day-1.html'), 'utf8');
const study = fs.readFileSync(path.join(ROOT, 'study.js'), 'utf8');
const topics = JSON.parse(fs.readFileSync(path.join(ROOT, 'study-data/topics.json'), 'utf8'));
const quiz = JSON.parse(fs.readFileSync(path.join(ROOT, 'study-data/kanji-day-1-quiz.json'), 'utf8'));

assert.equal(data.item_count, 282);
assert.equal(data.items.length, 282);
assert.equal(data.items[0].lemma_jp, '包む');
assert.equal(data.items[0].han_viet, 'Bao');
assert.equal(data.items[0].meaning_vi, 'Gói, bọc');
assert.equal(data.items[151].lemma_jp, '応用');
assert.equal(data.items[281].lemma_jp, '黒板');
assert.equal((html.match(/class="entry"/g) || []).length, 282);
assert.equal((html.match(/class="hv"/g) || []).length, 282);
assert.match(html, /Ngày 1 - Danh sách Kanji/);
assert.match(html, /exam-kanji-day-1-list\.css/);
assert.match(html, /exam-kanji-day-1-list\.js/);
assert.match(quizHtml, /Ngày 1 - Trắc nghiệm kanji/);
assert.doesNotMatch(quizHtml, /<h1>Ngày 1 - Kanji<\/h1>/);
assert.match(study, /id: 'kanji-day-1-list'/);
assert.match(study, /exam-kanji-day-1-list\.html/);
assert.match(study, /Ngày 1 - Trắc nghiệm kanji/);
assert.equal(topics.find(item => item.id === 'kanji-day-1-quiz').title, 'Ngày 1 - Trắc nghiệm kanji');
assert.equal(quiz.title, 'Ngày 1 - Trắc nghiệm kanji');
console.log('test-kanji-day-1-list PASS: 282 entries + Day 1 list/quiz titles');

assert.match(html, /class="review-quick" href="[.]\/exam-kanji-day-1[.]html">Trắc nghiệm →/);
assert.match(html, /class="review-title-row"/);
