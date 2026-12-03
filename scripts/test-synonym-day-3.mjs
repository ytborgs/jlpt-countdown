import assert from 'assert';
import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const read = rel => fs.readFileSync(path.join(ROOT, rel), 'utf8');
const data = JSON.parse(read('study-data/synonym-day-3.json'));
const html = read('exam-synonym-day-3.html');
const study = read('study.js');
const sw = read('sw.js');

assert.equal(data.item_count, 100);
assert.equal(data.items.length, 100);
assert.equal(data.items[0].stt, 1);
assert.equal(data.items[99].stt, 100);
assert.equal(data.items[0].lemma_jp, '売り切れる');
assert.equal(data.items[0].synonym_jp, '全部売れる');
assert.equal(data.items[0].meaning_vi, 'Bán hết');
assert.equal(data.items[0].lemma_reading, 'うりきれる');
assert.equal(data.items[0].synonym_reading, 'ぜんぶうれる');
assert.match(data.items[0].han_viet || '', /MẠI/i);

assert.equal((html.match(/class="entry"/g) || []).length, 100);
assert.match(html, /Ngày 3 - 100 câu đồng nghĩa/);
assert.match(html, /exam-synonym-day-3\.css/);
assert.match(html, /exam-synonym-day-3\.js/);
assert.doesNotMatch(html, /Vô Diện|VÔ DIỆN|tranvantien|CloudDocs/);

assert.match(study, /id: 'synonym-day-3'/);
assert.match(study, /exam-synonym-day-3\.html/);
assert.match(sw, /exam-synonym-day-3\.html/);
assert.match(sw, /synonym-day-3\.json/);

const pageScript = read('exam-synonym-day-3.js');
assert.match(pageScript, /const topicId = 'exam-synonym-day-3'/);
assert.match(pageScript, /patchStudyKnown\(topicId, entry.id, input.checked\)/);

const css = read('exam-synonym-day-3.css');
assert.match(css, /repeat\(3, minmax\(0, 1fr\)\)/);

console.log(`test-synonym-day-3 PASS: ${data.item_count} pairs, verify ${data.needs_verify_count}`);

assert.equal(data.items.find(x => x.stt === 1).synonym_jp, '全部売れる');
assert.equal(data.items.find(x => x.stt === 46).synonym_reading, 'なにもかえない');
assert.equal(data.items.find(x => x.stt === 64).synonym_reading, 'おおすぎてのこる');
