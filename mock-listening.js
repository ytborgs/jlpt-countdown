/** Luyện nghe mô phỏng — separate from the written mock: audio is synthetic and the structure is simplified.
 *  Audio starts only from a tap on the native player (required by Safari iOS). */
import { LISTENING_SETS, MONDAI_NAMES, loadState, saveState } from './mock-core.js?v=84';
import { h, inline } from './mock-render.js?v=84';

const V = new URL(import.meta.url).searchParams.get('v');
const dataUrl = file => `./study-data/mock/${file}${V ? `?v=${V}` : ''}`;

const app = document.getElementById('app');
const statusEl = document.getElementById('mock-status');
const storage = (() => { try { return window.localStorage; } catch { return { getItem: () => null, setItem: () => { throw new Error('no storage'); } }; } })();
const state = loadState(storage);
const save = () => saveState(storage, state);
const accepts = (it, key) => (it.accepted_answers || [it.correct_answer]).includes(key);
const answers = () => state.listening;   // { [itemId]: "3" }
let tab = 'all';
let ruby = state.prefs.ruby;
let items = [];
const shown = new Set();                  // items whose hidden choices were revealed this visit

function card(it, idx) {
  const given = answers()[it.id];
  const done = given !== undefined;
  const optionsVisible = it.choices_visible_in_test || shown.has(it.id) || done;
  const audio = h('audio', { class: 'player', controls: true, preload: 'none', playsinline: true, src: `./study-data/mock/${it.audio_file}`, 'aria-label': `Âm thanh câu ${idx + 1}` });
  const wrap = h('section', { class: 'mock-card l-card', 'data-qid': it.id },
    h('div', { class: 'q-head' }, h('span', { class: 'q-no' }, `Câu ${idx + 1}`), h('span', { class: 'q-tag' }, `${it.mondai} ${MONDAI_NAMES[it.mondai] || ''}`), h('span', {}, `${Math.round(it.audio_duration_sec)} giây`)),
    h('p', { class: 'mock-note' }, 'Nhấn ▶ để nghe (có thể nghe lại). Đề và câu hỏi nằm trong âm thanh.'), audio);
  if (!optionsVisible) {
    wrap.append(h('p', { class: 'mock-note' }, 'Dạng này trong đề thật chỉ có đáp án qua âm thanh.'),
      h('button', { type: 'button', class: 'mock-btn', onclick: () => { shown.add(it.id); render(); } }, 'Hiện các lựa chọn (không có trong đề thật)'));
    return wrap;
  }
  const analysis = Object.fromEntries((it.choice_analyses || []).map(a => [a.key, a]));
  const list = h('div', { class: 'choices', role: 'group', 'aria-label': 'Đáp án' });
  for (const c of it.choices) {
    const result = done ? (accepts(it, c.key) ? 'correct' : c.key === given ? 'wrong-picked' : null) : null;
    list.append(h('button', {
      type: 'button', class: 'choice', 'data-result': result, 'aria-pressed': c.key === given ? 'true' : 'false', disabled: done,
      onclick: () => { answers()[it.id] = c.key; save(); render(); },
    }, h('span', { class: 'ck' }, c.key), h('span', { class: 'ct', lang: 'ja' }, inline(c.text_jp, c.text_ruby, ruby), done && analysis[c.key] ? h('span', { class: 'why' }, analysis[c.key].reason_vi) : null)));
  }
  wrap.append(list);
  if (done) {
    const ok = accepts(it, given);
    const ex = h('div', { class: 'explain' });
    if (it.intro_jp) ex.append(h('span', { class: 'lbl' }, 'Tình huống'), h('p', { lang: 'ja' }, inline(it.intro_jp, null, false)));
    if (it.question_jp) ex.append(h('span', { class: 'lbl' }, 'Câu hỏi'), h('p', { lang: 'ja' }, it.question_jp));
    ex.append(h('span', { class: 'lbl' }, 'Lời thoại'));
    for (const s of it.script) ex.append(h('p', { class: 'transcript-line', lang: 'ja' }, h('b', {}, s.speaker), inline(s.text_jp, s.text_ruby, ruby)));
    if (it.script_vi) ex.append(h('span', { class: 'lbl' }, 'Dịch'), h('p', {}, it.script_vi));
    wrap.append(h('p', { class: 'verdict', 'data-ok': ok ? '1' : '0' }, ok ? '✓ Đúng' : `✗ Sai · Đáp án chấp nhận: ${(it.accepted_answers || [it.correct_answer]).join(' / ')}`), ex,
      h('button', { type: 'button', class: 'mock-btn', onclick: () => { delete answers()[it.id]; shown.delete(it.id); save(); render(); } }, 'Làm lại câu này'));
  }
  return wrap;
}

function render() {
  const keep = scrollY;
  app.replaceChildren();
  const list = tab === 'all' ? items : items.filter(i => i.setId === tab);
  const done = items.filter(i => answers()[i.id] !== undefined);
  const right = done.filter(i => accepts(i, answers()[i.id])).length;
  statusEl.textContent = `${done.length}/${items.length} · đúng ${right}`;
  app.append(
    h('section', { class: 'mock-card' }, h('h2', {}, 'Luyện nghe mô phỏng · 16 câu'),
      h('p', { class: 'mock-note' }, 'Âm thanh do giọng đọc máy tạo ra, cấu trúc rút gọn và không giống đề nghe thật (tốc độ, ngữ điệu, tiếng ồn, tranh minh họa). Dùng để luyện nắm nội dung, không phải để đánh giá trình độ. Đề tự biên soạn, chưa có người bản ngữ duyệt.'),
      h('div', { class: 'chips' },
        h('button', { type: 'button', class: 'chip', 'aria-pressed': tab === 'all' ? 'true' : 'false', onclick: () => { tab = 'all'; render(); } }, `Tất cả ${items.length}`),
        LISTENING_SETS.map(s => h('button', { type: 'button', class: 'chip', 'aria-pressed': tab === s.id ? 'true' : 'false', onclick: () => { tab = s.id; render(); } }, `${s.title} ${s.count}`)),
        h('button', { type: 'button', class: 'chip', 'aria-pressed': ruby ? 'true' : 'false', onclick: () => { ruby = !ruby; state.prefs.ruby = ruby; save(); render(); } }, 'Furigana')),
      h('div', { class: 'mock-actions' }, h('button', { type: 'button', class: 'mock-btn danger', onclick: () => { if (confirm('Xoá kết quả luyện nghe?')) { for (const k of Object.keys(answers())) delete answers()[k]; shown.clear(); save(); render(); } } }, 'Xoá kết quả'))),
    ...list.map(it => card(it, items.indexOf(it))));
  scrollTo(0, keep);
}

(async () => {
  try {
    for (const s of LISTENING_SETS) {
      const doc = await (await fetch(dataUrl(s.file))).json();
      for (const it of doc.items) items.push({ ...it, setId: s.id });
    }
  } catch {
    app.append(h('p', { class: 'mock-note' }, 'Không tải được đề nghe. Kiểm tra kết nối rồi tải lại trang.'));
    return;
  }
  render();
})();
