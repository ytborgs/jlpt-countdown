/** Thi mô phỏng JLPT N3 (RELEASE 76): data schema, counts, audio paths, timer / submit / restore, no answer leakage. */
import assert from 'assert';
import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';
import * as core from '../mock-core.js';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const DIR = path.join(ROOT, 'study-data', 'mock');
const load = name => JSON.parse(fs.readFileSync(path.join(DIR, `${name}.json`), 'utf8'));
const KANJI = /[一-鿿々]/;

/* ---------- data ---------- */
const EXPECT = { 'mock-n3-01': 73, 'mini-mock-n3-01': 40 };
const LISTEN = { 'mock-n3-01-listening': { n: 10, L1: 3, L2: 2, L3: 1, L5: 4 }, 'mini-mock-n3-01-listening': { n: 6, L1: 2, L2: 2, L5: 2 } };
const rubyText = segs => segs.map(s => s.t).join('');
const checkRuby = (text, segs, where) => { if (segs && segs.length) assert.equal(rubyText(segs), text, `ruby text mismatch: ${where}`); };

for (const [name, count] of Object.entries(EXPECT)) {
  const doc = load(name);
  assert.equal(doc.type, 'mock_test');
  assert.equal(doc.status, 'self_checked', `${name} must stay self_checked`);
  assert.match(doc.disclaimer, /Không phải đề chính thức/);
  const flat = core.flatten(doc);
  assert.equal(flat.questions.length, count, `${name} question count`);
  assert.equal(doc.item_count, count);
  assert.equal(new Set(flat.questions.map(q => q.id)).size, count, 'duplicate ids');
  const set = core.SETS[name];
  assert.ok(set, `${name} registered`);
  // every question belongs to exactly one section; section counts add up
  let sum = 0;
  for (const s of set.sections) sum += core.questionsOfSection(set, flat, s.id).length;
  assert.equal(sum, count, 'sections must cover all questions');
  const secMeta = Object.fromEntries(doc.sections.map(s => [s.code, s.count]));
  for (const [code, n] of Object.entries(secMeta)) assert.equal(flat.questions.filter(q => q.mondai === code).length, n, `${name} ${code} count`);
  for (const q of flat.questions) {
    const w = `${name}/${q.id}`;
    assert.equal(q.choices.length, 4, w);
    assert.ok(q.choices.some(c => c.key === q.correct_answer), `${w} answer key`);
    assert.notEqual(q.verification_status, 'verified');
    assert.notEqual(q.verification_status, 'official');
    assert.equal(q.verification_status, 'self_checked', w);
    assert.ok(q.translation_vi || q.completed_vi || q.mondai.startsWith('R') || q.mondai === 'G3', `${w} translation`);
    const an = q.choice_analyses || [];
    assert.equal(an.length, 4, `${w} analyses`);
    assert.equal(an.filter(a => a.status === 'correct').length, 1, `${w} exactly one correct analysis`);
    assert.equal(an.find(a => a.status === 'correct').key, q.correct_answer, `${w} analysis vs answer`);
    assert.ok(!('knowledge_source_refs' in q), `${w} must not ship internal source refs`);
    checkRuby(q.stem_jp || '', q.stem_ruby, `${w} stem`);
    for (const c of q.choices) checkRuby(c.text_jp, c.text_ruby, `${w} choice`);
    if (q.mondai === 'M2') assert.ok(q.choices.every(c => !c.text_ruby), `${w}: M2 choices must have no ruby`);
    if (q.mondai === 'M1') {
      const under = (q.stem_jp.match(/＿(.+?)＿/) || [])[1];
      assert.ok(under, `${w} underline`);
      assert.ok(!(q.stem_ruby || []).some(s => s.r && under.includes(s.t) && KANJI.test(s.t)), `${w}: underlined word must not carry ruby`);
    }
    if (q.mondai === 'G2') {
      assert.equal(q.star_position, 3);
      assert.equal(q.correct_order.length, 4);
      assert.equal(q.correct_order[2], q.correct_answer, `${w} ★ answer = 3rd slot`);
      assert.ok(q.stem_jp.includes('＿＿ ＿＿ ★ ＿＿'));
      assert.ok(q.completed_jp && !q.completed_jp.includes('＿'));
    }
  }
  for (const g of flat.groups) if (g.passage) { checkRuby(g.passage.passage_jp, g.passage.passage_ruby, `${name}/${g.id} passage`); assert.ok(g.passage.passage_vi); }
  // answer positions stay roughly balanced (no key-position giveaway)
  const pos = { 1: 0, 2: 0, 3: 0, 4: 0 };
  for (const q of flat.questions) pos[q.correct_answer] += 1;
  for (const k of Object.keys(pos)) assert.ok(pos[k] >= count * 0.18, `${name} answer position ${k} too rare`);
}

const audioSeen = new Set();
for (const [name, exp] of Object.entries(LISTEN)) {
  const doc = load(name);
  assert.equal(doc.status, 'self_checked');
  assert.equal(doc.items.length, exp.n, `${name} count`);
  for (const mondai of ['L1', 'L2', 'L3', 'L5']) assert.equal(doc.items.filter(i => i.mondai === mondai).length, exp[mondai] || 0, `${name} ${mondai}`);
  for (const it of doc.items) {
    assert.equal(it.exam_fidelity, 'low');
    assert.match(it.audio_file, /^audio\/[a-z0-9-]+\.m4a$/);
    const file = path.join(DIR, it.audio_file);
    assert.ok(fs.existsSync(file) && fs.statSync(file).size > 10000, `missing audio ${it.audio_file}`);
    assert.ok(!audioSeen.has(it.audio_file), 'audio reused');
    audioSeen.add(it.audio_file);
    assert.ok(it.audio_duration_sec > 5);
    assert.equal(it.choices.length, 4);
    assert.equal(it.choice_analyses.filter(a => a.status === 'correct').length, 1);
    assert.equal(it.choice_analyses.find(a => a.status === 'correct').key, it.correct_answer);
    assert.ok(it.script.length >= 1 && it.script_vi);
    assert.equal(it.verification_status, 'self_checked');
    for (const s of it.script) checkRuby(s.text_jp, s.text_ruby, `${it.id} script`);
    for (const c of it.choices) checkRuby(c.text_jp, c.text_ruby, `${it.id} choice`);
    assert.ok(typeof it.choices_visible_in_test === 'boolean');
  }
}
assert.equal(audioSeen.size, 16);
const onDisk = fs.readdirSync(path.join(DIR, 'audio')).filter(f => f.endsWith('.m4a'));
assert.equal(onDisk.length, 16, 'no stray audio files');
for (const f of fs.readdirSync(DIR)) if (f.endsWith('.json')) assert.ok(!/\/Users\/|iCloud/.test(fs.readFileSync(path.join(DIR, f), 'utf8')), `${f} contains a machine path`);

/* ---------- exam logic ---------- */
const set = core.SETS['mini-mock-n3-01'];
const flat = core.flatten(load('mini-mock-n3-01'));
assert.deepEqual(set.sections.map(s => s.minutes), [20, 25]);
assert.deepEqual(core.SETS['mock-n3-01'].sections.map(s => s.minutes), [30, 70], 'full mock follows the 30 + 70 minute split');
const T0 = 1_000_000;
const att = core.createAttempt(set, T0);
const vq = core.questionsOfSection(set, flat, 'vocab');
assert.equal(core.startSection(att, 'vocab', T0).status, 'running');
assert.equal(core.remainingMs(att.sections.vocab, T0 + 60_000), 19 * 60_000);
assert.equal(core.setAnswer(att.sections.gram, vq[0].id, '1'), false, 'cannot answer an idle section');
core.setAnswer(att.sections.vocab, vq[0].id, vq[0].correct_answer);
core.setAnswer(att.sections.vocab, vq[1].id, vq[1].correct_answer === '1' ? '2' : '1');
assert.equal(core.toggleFlag(att.sections.vocab, vq[2].id), true);
assert.equal(core.unansweredCount(att.sections.vocab, vq), vq.length - 2);

// reload: serialize, restore, remaining time is preserved (time away is not counted)
core.checkpoint(att.sections.vocab, T0 + 90_000);
const mem = new Map();
const store = { getItem: k => mem.get(k) ?? null, setItem: (k, v) => mem.set(k, v) };
const state = core.emptyState();
state.attempts[set.id] = att;
assert.ok(core.saveState(store, state));
const back = core.loadState(store).attempts[set.id];
core.resumeSection(back.sections.vocab, T0 + 9_999_999);
assert.equal(core.remainingMs(back.sections.vocab, T0 + 9_999_999), 20 * 60_000 - 90_000);
assert.equal(back.sections.vocab.answers[vq[0].id], vq[0].correct_answer);
assert.deepEqual(back.sections.vocab.flags, [vq[2].id]);
core.pruneAttempt(back, flat.questions.slice(0, 5));
assert.ok(Object.keys(back.sections.vocab.answers).every(id => flat.questions.slice(0, 5).some(q => q.id === id)));

// timer end → expired → graded on submit
const t = core.createAttempt(set, T0);
core.startSection(t, 'vocab', T0);
assert.equal(core.isExpired(t.sections.vocab, T0 + 20 * 60_000 - 1), false);
assert.equal(core.isExpired(t.sections.vocab, T0 + 20 * 60_000), true);
core.setAnswer(t.sections.vocab, vq[0].id, vq[0].correct_answer);
const res = core.submitSection(t.sections.vocab, vq, T0 + 25 * 60_000, 'timeout');
assert.equal(res.correct, 1);
assert.equal(res.total, vq.length);
assert.equal(res.unanswered, vq.length - 1);
assert.equal(res.reason, 'timeout');
assert.equal(core.remainingMs(t.sections.vocab, T0 + 99e6), 0);
assert.equal(core.setAnswer(t.sections.vocab, vq[1].id, '1'), false, 'no edits after submit');
assert.equal(core.submitSection(t.sections.vocab, vq, T0 + 26 * 60_000), res, 'submit is idempotent');
assert.ok(!('scaledScore' in res) && !('jlptScore' in res), 'percent only, no official JLPT score');
assert.equal(res.percent, Math.round(100 / vq.length));
assert.equal(core.attemptDone(t), false);
core.startSection(t, 'gram', T0);
core.submitSection(t.sections.gram, core.questionsOfSection(set, flat, 'gram'), T0, 'manual');
assert.equal(core.attemptDone(t), true);
assert.equal(core.currentSectionId(set, att), 'vocab');

// full marks / by mondai
const perfect = core.createAttempt(set, T0);
core.startSection(perfect, 'vocab', T0);
for (const q of vq) core.setAnswer(perfect.sections.vocab, q.id, q.correct_answer);
const pr = core.gradeSection(perfect.sections.vocab, vq);
assert.equal(pr.percent, 100);
assert.equal(Object.values(pr.byMondai).reduce((a, m) => a + m.total, 0), vq.length);

// corrupt / missing storage never throws
assert.deepEqual(core.loadState({ getItem: () => '{not json' }).attempts, {});
assert.equal(core.saveState({ setItem: () => { throw new Error('quota'); } }, state), false);

/* ---------- practice ---------- */
const ps = core.emptyState();
const q0 = flat.questions[0];
const wrongKey = q0.correct_answer === '1' ? '2' : '1';
assert.equal(core.answerPractice(ps, set.id, q0, wrongKey), false);
assert.equal(core.answerPractice(ps, set.id, flat.questions[1], flat.questions[1].correct_answer), true);
assert.equal(core.practiceStatus(ps, set.id, q0), 'bad');
assert.deepEqual(core.filterQuestions(ps, set.id, flat.questions, 'bad', 'all').map(q => q.id), [q0.id]);
assert.equal(core.filterQuestions(ps, set.id, flat.questions, 'new', 'all').length, flat.questions.length - 2);
assert.equal(core.resetWrong(ps, set.id, flat.questions), 1);
assert.equal(core.practiceStatus(ps, set.id, q0), 'new');
assert.equal(core.practiceStatus(ps, set.id, flat.questions[1]), 'ok', 'redo keeps correct answers');
assert.equal(core.fmtClock(65_000), '01:05');
assert.equal(core.fmtClock(-5), '00:00');

// practice / listening state is separate from the existing study progress keys
assert.equal(core.MOCK_KEY, 'jlpt-mock-v1');
assert.ok(!['jlpt-study-progress-v1', 'jlpt-study-known-v1'].includes(core.MOCK_KEY));
const touched = [];
core.saveState({ setItem: k => touched.push(k) }, ps);
assert.deepEqual(touched, ['jlpt-mock-v1']);

/* ---------- stem rendering tokens ---------- */
assert.deepEqual(core.stemPieces('学校の＿規則＿を').map(p => [p.type, p.t, p.under]), [['seg', '学校の', false], ['seg', '規則', true], ['seg', 'を', false]]);
assert.equal(core.stemPieces('A＿＿ ＿＿ ★ ＿＿B')[1].type, 'blanks');
assert.equal(core.stemPieces([{ t: '＿' }, { t: '短気', r: 'たんき' }, { t: '＿だ' }]).find(p => p.t === '短気').under, true, 'underline may span ruby segments');

/* ---------- exam mode renders no answers, translations or analyses ---------- */
class Node_ {
  constructor(tag) { this.nodeType = 1; this.tag = tag; this.children = []; this.attrs = {}; this.className = ''; this.textContent_ = ''; }
  setAttribute(k, v) { this.attrs[k] = String(v); }
  addEventListener() {}
  append(...k) { this.children.push(...k); }
  get text() { return this.textContent_ + this.children.map(c => (typeof c === 'string' ? c : c.text)).join(''); }
}
globalThis.document = {
  createElement: tag => new Node_(tag),
  createTextNode: text => ({ nodeType: 3, text: String(text) }),
  createDocumentFragment: () => new Node_('#frag'),
};
const render = await import('../mock-render.js');
const dump = n => (n.text || '') + (n.children || []).map(c => (c.attrs ? Object.values(c.attrs).join(' ') + ' ' : '') + (c.children ? dump(c) : '')).join(' ');
for (const q of flat.questions.filter(x => x.mondai !== 'R7')) {
  const examCard = render.questionCard(q, { mode: 'exam', number: 1, ruby: false });
  const examText = dump(examCard);
  if (q.translation_vi) assert.ok(!examText.includes(q.translation_vi), `${q.id}: translation leaked in exam mode`);
  for (const a of q.choice_analyses) assert.ok(!examText.includes(a.reason_vi), `${q.id}: analysis leaked in exam mode`);
  if (q.tip_vi) assert.ok(!examText.includes(q.tip_vi));
  if (q.completed_jp) assert.ok(!examText.includes(q.completed_jp), `${q.id}: completed sentence leaked`);
  const done = dump(render.questionCard(q, { mode: 'answered', number: 1, given: q.correct_answer, ruby: true }));
  for (const a of q.choice_analyses) assert.ok(done.includes(a.reason_vi), `${q.id}: analysis missing after answering`);
  assert.ok(!/knowledge_source|jlpt-n3-20/.test(done), `${q.id}: source note shown to learner`);
}
console.log(`test-mock-n3 PASS (${Object.values(EXPECT).join('+')} written, ${audioSeen.size} listening)`);

const revised = core.flatten(load('mock-n3-01')).questions;
const findQ = id => revised.find(q => q.id === id);
assert.equal(findQ('mock01-g1-07').stem_jp.replace('（　）',findQ('mock01-g1-07').choices[1].text_jp),'来月から、会社の近くに引っ越すことにした。');
for (const name of Object.keys(EXPECT)) for (const q of core.flatten(load(name)).questions.filter(q=>q.mondai==='G2')) {
  const byKey = Object.fromEntries(q.choices.map(c=>[c.key,c.text_jp]));
  assert.equal(q.stem_jp.replace('＿＿ ＿＿ ★ ＿＿',q.correct_order.map(k=>byKey[k]).join('')),q.completed_jp,q.id);
}
for (const it of load('mock-n3-01-listening').items.filter(i=>i.accepted_answers)) {
  assert.ok(it.accepted_answers.includes(it.correct_answer));
  assert.equal(it.choice_analyses.filter(a=>a.status==='accepted').length,it.accepted_answers.length-1);
  for (const k of it.accepted_answers) assert.ok(it.choices.some(c=>c.key===k));
}
