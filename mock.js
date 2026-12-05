/** Thi mô phỏng JLPT N3 — written test: exam mode (timed) and practice mode. */
import {
  SETS, MONDAI_NAMES, DISCLAIMER, flatten, groupsOfSection, questionsOfSection, createAttempt, startSection, remainingMs,
  checkpoint, resumeSection, isExpired, setAnswer, toggleFlag, unansweredCount, submitSection, attemptDone, currentSectionId,
  loadState, saveState, pruneAttempt, answerPractice, practiceStatus, practiceOf, resetWrong, filterQuestions, fmtClock,
} from './mock-core.js?v=82';
import { h, passageEl, questionCard } from './mock-render.js?v=82';

const V = new URL(import.meta.url).searchParams.get('v');
const dataUrl = file => `./study-data/mock/${file}${V ? `?v=${V}` : ''}`;

const params = new URLSearchParams(location.search);
const set = SETS[params.get('set')] || SETS['mock-n3-01'];
const mode = ['exam', 'practice', 'review'].includes(params.get('mode')) ? params.get('mode') : 'home';
const app = document.getElementById('app');
const statusEl = document.getElementById('mock-status');
const titleEl = document.getElementById('mock-title');
const backEl = document.getElementById('mock-back');
const foot = document.getElementById('mock-foot');
const storage = (() => { try { return window.localStorage; } catch { return { getItem: () => null, setItem: () => { throw new Error('no storage'); } }; } })();

let flat;
let state = loadState(storage);
let timerId = 0;
let saveFailed = false;
const save = () => { saveFailed = !saveState(storage, state); };
const go = (m, extra = {}) => {
  const q = new URLSearchParams({ set: set.id, ...(m === 'home' ? {} : { mode: m }), ...extra });
  location.assign(`./mock.html?${q}`);
};
const clear = () => { clearInterval(timerId); app.replaceChildren(); foot.replaceChildren(); foot.hidden = true; statusEl.replaceChildren(); };
const secName = id => set.sections.find(s => s.id === id);
const counts = id => questionsOfSection(set, flat, id).length;

/* ======================= HOME ======================= */
function home() {
  clear();
  titleEl.textContent = set.title;
  backEl.href = './exam-prep.html'; backEl.textContent = '← Ôn tủ';
  const att = state.attempts[set.id];
  const total = flat.questions.length;
  const p = practiceOf(state, set.id);
  const done = Object.keys(p.answers).length;
  app.append(
    h('section', { class: 'mock-card' }, h('h2', {}, `${set.title} · ${set.sub}`), h('p', { class: 'mock-note' }, DISCLAIMER)),
    h('div', { class: 'mock-sections' }, set.sections.map(s => h('div', { class: 'mock-card mock-sec' }, h('h3', { lang: 'ja' }, s.name),
      h('small', {}, `${s.desc} · ${counts(s.id)} câu · ${s.minutes} phút`)))),
  );
  const examCard = h('section', { class: 'mock-card' }, h('h2', {}, 'Thi thử (tính giờ)'),
    h('p', { class: 'mock-note' }, 'Không có đáp án, dịch hay furigana thêm trước khi nộp. Có thể chuyển câu, đánh dấu xem lại. Bài tự lưu, kể cả thời gian còn lại. Chấm khi nộp hoặc hết giờ từng phần.'));
  const acts = h('div', { class: 'mock-actions' });
  if (att && !attemptDone(att)) {
    const sid = currentSectionId(set, att);
    const sec = att.sections[sid];
    acts.append(h('button', { type: 'button', class: 'mock-btn primary', onclick: () => go('exam') }, `Tiếp tục: ${secName(sid).name} (${sec.status === 'idle' ? 'chưa bắt đầu' : 'còn ' + fmtClock(sec.remainingMs)})`),
      h('button', { type: 'button', class: 'mock-btn danger', onclick: () => { if (confirm('Bỏ bài thi đang làm và bắt đầu lại?')) { delete state.attempts[set.id]; save(); home(); } } }, 'Làm lại từ đầu'));
  } else if (att) {
    acts.append(h('button', { type: 'button', class: 'mock-btn primary', onclick: () => go('review') }, 'Xem kết quả & giải thích'),
      h('button', { type: 'button', class: 'mock-btn', onclick: () => { if (confirm('Bắt đầu lượt thi mới? Kết quả lượt trước sẽ bị thay.')) { delete state.attempts[set.id]; save(); go('exam'); } } }, 'Thi lại'));
  } else acts.append(h('button', { type: 'button', class: 'mock-btn primary', onclick: () => go('exam') }, 'Bắt đầu thi thử'));
  examCard.append(acts);
  const prCard = h('section', { class: 'mock-card' }, h('h2', {}, 'Luyện tập'),
    h('p', { class: 'mock-note' }, `Hiện đáp án và giải thích ngay, có furigana và dịch. Đã làm ${done}/${total} câu.`),
    h('div', { class: 'mock-actions' }, h('button', { type: 'button', class: 'mock-btn primary', onclick: () => go('practice') }, 'Vào luyện tập')));
  app.append(examCard, prCard);
  if (saveFailed) app.append(h('p', { class: 'mock-note' }, 'Không lưu được tiến độ trên thiết bị này.'));
}

/* ======================= EXAM ======================= */
let curSec = null;
let secGroups = [];
let secQuestions = [];
let page = 0;

function examEntry() {
  let att = state.attempts[set.id];
  if (!att) { att = state.attempts[set.id] = createAttempt(set, Date.now()); save(); }
  pruneAttempt(att, flat.questions);
  if (attemptDone(att)) return go('review');
  const sid = currentSectionId(set, att);
  openSection(att, sid);
}

function openSection(att, sid) {
  curSec = sid;
  secGroups = groupsOfSection(set, flat, sid);
  secQuestions = questionsOfSection(set, flat, sid);
  const sec = att.sections[sid];
  if (sec.status === 'idle') return sectionIntro(att, sid);
  resumeSection(sec, Date.now());
  if (isExpired(sec, Date.now())) { finishSection(att, sid, 'timeout'); return; }
  page = Math.min(Math.max(0, sec.page || 0), secGroups.length - 1);
  save();
  renderExam(att);
  timerId = setInterval(() => tick(att), 1000);
}

function sectionIntro(att, sid) {
  clear();
  const s = secName(sid);
  titleEl.textContent = `${set.title} · ${s.name}`;
  backEl.href = `./mock.html?set=${set.id}`; backEl.textContent = '← Menu';
  const order = set.sections.indexOf(s) + 1;
  app.append(h('section', { class: 'mock-card' }, h('h2', { lang: 'ja' }, `Phần ${order}/${set.sections.length}: ${s.name}`),
    h('p', {}, `${counts(sid)} câu · ${s.minutes} phút.`),
    h('p', { class: 'mock-note' }, 'Đồng hồ bắt đầu chạy khi bấm "Bắt đầu" và dừng khi bạn nộp phần này. Hết giờ, bài sẽ được nộp tự động. Nếu đóng trang, đồng hồ giữ nguyên số phút còn lại lúc đóng.'),
    h('div', { class: 'mock-actions' }, h('button', { type: 'button', class: 'mock-btn primary', onclick: () => { startSection(att, sid, Date.now()); save(); openSection(att, sid); } }, 'Bắt đầu'))));
}

function tick(att) {
  const sec = att.sections[curSec];
  if (sec.status !== 'running') return;
  const now = Date.now();
  if (isExpired(sec, now)) { finishSection(att, curSec, 'timeout'); return; }
  checkpoint(sec, now); save();
  paintStatus(att);
}

function paintStatus(att) {
  const sec = att.sections[curSec];
  const left = remainingMs(sec, Date.now());
  const un = unansweredCount(sec, secQuestions);
  statusEl.replaceChildren(h('span', { class: 'mock-timer', 'data-low': left < 5 * 60000 ? '1' : '0', role: 'timer', 'aria-label': 'Thời gian còn lại' }, fmtClock(left)), h('span', {}, `Chưa làm ${un}`));
}

const numberOf = q => secQuestions.indexOf(q) + 1;

function renderExam(att) {
  const sec = att.sections[curSec];
  sec.page = page;
  const g = secGroups[page];
  app.replaceChildren();
  titleEl.textContent = `${secName(curSec).name} · ${page + 1}/${secGroups.length}`;
  backEl.href = `./mock.html?set=${set.id}`; backEl.textContent = '← Menu';
  paintStatus(att);
  const pe = passageEl(g, false);
  if (pe) app.append(pe);
  for (const q of g.questions) {
    app.append(questionCard(q, {
      mode: 'exam', number: numberOf(q), given: sec.answers[q.id], ruby: false, flagged: sec.flags.includes(q.id),
      onPick: key => { setAnswer(sec, q.id, key); checkpoint(sec, Date.now()); save(); renderExam(att); },
      onFlag: () => { toggleFlag(sec, q.id); save(); renderExam(att); },
    }));
  }
  foot.hidden = false;
  foot.replaceChildren(
    h('button', { type: 'button', class: 'mock-btn', disabled: page === 0, onclick: () => { page -= 1; save(); renderExam(att); scrollTo(0, 0); } }, '‹ Trước'),
    h('button', { type: 'button', class: 'mock-btn grow', onclick: () => navigator_(att) }, `Danh sách (${unansweredCount(sec, secQuestions)})`),
    page === secGroups.length - 1
      ? h('button', { type: 'button', class: 'mock-btn primary', onclick: () => confirmSubmit(att) }, 'Nộp bài')
      : h('button', { type: 'button', class: 'mock-btn', onclick: () => { page += 1; save(); renderExam(att); scrollTo(0, 0); } }, 'Sau ›'));
}

function navigator_(att) {
  const sec = att.sections[curSec];
  const dlg = h('dialog', { class: 'mock-card', style: 'max-width:560px;width:calc(100% - 24px);padding:14px;color:var(--text);background:var(--card);border:1px solid var(--line);border-radius:14px' });
  const grid = h('div', { class: 'nav-grid' });
  secQuestions.forEach((q, i) => {
    const gi = secGroups.findIndex(g => g.questions.includes(q));
    grid.append(h('button', {
      type: 'button', class: 'nav-cell', 'data-st': gi === page ? 'cur' : (q.id in sec.answers ? 'ans' : ''), 'data-flag': sec.flags.includes(q.id) ? '1' : '0',
      'aria-label': `Câu ${i + 1}${q.id in sec.answers ? ', đã làm' : ', chưa làm'}${sec.flags.includes(q.id) ? ', đã đánh dấu' : ''}`,
      onclick: () => { dlg.close(); page = gi; save(); renderExam(att); scrollTo(0, 0); },
    }, String(i + 1)));
  });
  const flagged = secQuestions.filter(q => sec.flags.includes(q.id)).length;
  dlg.append(h('h3', {}, 'Danh sách câu'),
    h('p', { class: 'legend' }, `Chưa làm: ${unansweredCount(sec, secQuestions)} · Đã đánh dấu: ${flagged} · Xanh = đã chọn, ⚑ = xem lại`), grid,
    h('div', { class: 'mock-actions' },
      h('button', { type: 'button', class: 'mock-btn', onclick: () => dlg.close() }, 'Đóng'),
      h('button', { type: 'button', class: 'mock-btn primary', onclick: () => { dlg.close(); confirmSubmit(att); } }, 'Nộp bài')));
  dlg.addEventListener('close', () => dlg.remove());
  document.body.append(dlg);
  dlg.showModal();
}

function confirmSubmit(att) {
  const sec = att.sections[curSec];
  const un = unansweredCount(sec, secQuestions);
  const msg = un ? `Còn ${un} câu chưa trả lời. Nộp phần này? Không thể sửa sau khi nộp.` : 'Nộp phần này? Không thể sửa sau khi nộp.';
  if (confirm(msg)) finishSection(att, curSec, 'manual');
}

function finishSection(att, sid, reason) {
  clearInterval(timerId);
  const qs = questionsOfSection(set, flat, sid);
  submitSection(att.sections[sid], qs, Date.now(), reason);
  if (attemptDone(att)) att.finishedAt = Date.now();
  save();
  sectionResult(att, sid, reason);
}

function resultTable(res) {
  const rows = Object.entries(res.byMondai).map(([m, v]) => h('tr', {}, h('td', { lang: 'ja' }, `${m} ${MONDAI_NAMES[m] || ''}`), h('td', {}, `${v.correct}/${v.total}`)));
  return h('table', { class: 'res' }, h('tr', {}, h('th', {}, 'Mondai'), h('th', {}, 'Đúng')), rows);
}

function sectionResult(att, sid, reason) {
  clear();
  const s = secName(sid);
  const res = att.sections[sid].result;
  titleEl.textContent = `Kết quả · ${s.name}`;
  backEl.href = `./mock.html?set=${set.id}`; backEl.textContent = '← Menu';
  app.append(h('section', { class: 'mock-card' },
    reason === 'timeout' ? h('p', { class: 'mock-note' }, 'Hết giờ — bài đã được nộp tự động.') : null,
    h('h2', { lang: 'ja' }, s.name), h('div', { class: 'big' }, `${res.correct}/${res.total}`),
    h('p', {}, `Tỷ lệ đúng ${res.percent}% · bỏ trống ${res.unanswered} câu`), resultTable(res),
    h('p', { class: 'mock-note' }, 'Đây là tỷ lệ câu đúng, không phải điểm JLPT chính thức (JLPT quy đổi điểm theo thang riêng).')));
  const acts = h('div', { class: 'mock-actions' });
  if (attemptDone(att)) acts.append(h('button', { type: 'button', class: 'mock-btn primary', onclick: () => go('review') }, 'Xem kết quả tổng & giải thích'));
  else acts.append(h('button', { type: 'button', class: 'mock-btn primary', onclick: () => examEntry() }, 'Sang phần tiếp theo'));
  acts.append(h('button', { type: 'button', class: 'mock-btn', onclick: () => go('home') }, 'Về menu'));
  app.append(acts);
}

/* ======================= REVIEW (after submit) ======================= */
function review() {
  clear();
  const att = state.attempts[set.id];
  if (!att || !attemptDone(att)) return go('home');
  titleEl.textContent = `${set.title} · Kết quả`;
  backEl.href = `./mock.html?set=${set.id}`; backEl.textContent = '← Menu';
  let ruby = state.prefs.ruby;
  let only = 'all';
  const wrap = h('div');
  const body = h('div');
  const draw = () => {
    body.replaceChildren();
    for (const s of set.sections) {
      const sec = att.sections[s.id];
      for (const g of groupsOfSection(set, flat, s.id)) {
        const qs = g.questions.filter(q => only === 'all' || sec.answers[q.id] !== q.correct_answer);
        if (!qs.length) continue;
        const pe = passageEl(g, ruby);
        if (pe) {
          body.append(pe);
          if (g.passage.passage_vi) body.append(h('details', { class: 'tr' }, h('summary', {}, 'Dịch đoạn văn'), h('p', {}, g.passage.passage_vi)));
        }
        for (const q of qs) body.append(questionCard(q, { mode: 'answered', number: secQuestions_(s.id).indexOf(q) + 1, given: sec.answers[q.id], ruby }));
      }
    }
    if (!body.childNodes.length) body.append(h('p', { class: 'mock-note' }, 'Không có câu sai.'));
  };
  const secQuestions_ = sid => questionsOfSection(set, flat, sid);
  const card = h('section', { class: 'mock-card' }, h('h2', {}, 'Kết quả'));
  let c = 0; let t = 0;
  for (const s of set.sections) {
    const r = att.sections[s.id].result; c += r.correct; t += r.total;
    card.append(h('h3', { lang: 'ja' }, `${s.name}: ${r.correct}/${r.total} (${r.percent}%)${r.reason === 'timeout' ? ' · hết giờ' : ''}`), resultTable(r));
  }
  card.append(h('p', {}, `Tổng: ${c}/${t} câu đúng (${t ? Math.round(c / t * 100) : 0}%).`),
    h('p', { class: 'mock-note' }, 'Tỷ lệ đúng không được quy đổi sang điểm JLPT chính thức. Đề tự biên soạn, chưa có người bản ngữ duyệt, nên kết quả chỉ để tham khảo.'));
  const chipRow = h('div', { class: 'chips' },
    ...[['all', 'Tất cả câu'], ['wrong', 'Chỉ câu sai/bỏ trống']].map(([k, label]) => h('button', { type: 'button', class: 'chip', 'data-f': '1', 'aria-pressed': only === k ? 'true' : 'false', onclick: e => { only = k; chipRow.querySelectorAll('[data-f]').forEach(b => b.setAttribute('aria-pressed', 'false')); e.currentTarget.setAttribute('aria-pressed', 'true'); draw(); } }, label)),
    h('button', { type: 'button', class: 'chip', 'aria-pressed': ruby ? 'true' : 'false', onclick: e => { ruby = !ruby; state.prefs.ruby = ruby; save(); e.currentTarget.setAttribute('aria-pressed', ruby ? 'true' : 'false'); draw(); } }, 'Furigana'));
  wrap.append(card, chipRow, body);
  app.append(wrap);
  draw();
}

/* ======================= PRACTICE ======================= */
let pFilter = 'all';
let pMondai = 'all';
let session = [];
let sIdx = 0;

function practice() {
  clear();
  titleEl.textContent = `${set.title} · Luyện tập`;
  backEl.href = `./mock.html?set=${set.id}`; backEl.textContent = '← Menu';
  const all = flat.questions;
  const list = filterQuestions(state, set.id, all, pFilter, pMondai);
  const st = { ok: 0, bad: 0, new: 0 };
  for (const q of all) st[practiceStatus(state, set.id, q)] += 1;
  const mondaiList = [...new Set(all.map(q => q.mondai))];
  app.append(h('section', { class: 'mock-card' },
    h('p', {}, `Đã làm ${st.ok + st.bad}/${all.length} · Đúng ${st.ok} · Sai ${st.bad}`),
    h('div', { class: 'progress', 'aria-hidden': 'true' }, h('i', { class: 'ok', style: `width:${st.ok / all.length * 100}%` }), h('i', { class: 'bad', style: `width:${st.bad / all.length * 100}%` })),
    h('div', { class: 'chips' },
      ...[['all', 'Tất cả'], ['new', 'Chưa làm'], ['ok', 'Đúng'], ['bad', 'Sai']].map(([k, label]) => h('button', { type: 'button', class: 'chip', 'aria-pressed': pFilter === k ? 'true' : 'false', onclick: () => { pFilter = k; practice(); } }, label)),
      h('select', { class: 'chip', 'aria-label': 'Lọc theo mondai', onchange: e => { pMondai = e.target.value; practice(); } },
        h('option', { value: 'all' }, 'Mọi mondai'), mondaiList.map(m => h('option', { value: m, selected: m === pMondai }, `${m} ${MONDAI_NAMES[m] || ''}`)))),
    h('div', { class: 'mock-actions' },
      h('button', { type: 'button', class: 'mock-btn primary', disabled: !list.length, onclick: () => startSession(list, Math.max(0, list.findIndex(q => practiceStatus(state, set.id, q) === 'new'))) }, `Bắt đầu phiên (${list.length})`),
      h('button', { type: 'button', class: 'mock-btn', disabled: !st.bad, onclick: () => redoWrong() }, `Làm lại câu sai (${st.bad})`)),
    saveFailed ? h('p', { class: 'mock-note' }, 'Không lưu được tiến độ trên thiết bị này.') : null));
  const rows = h('div', { class: 'rows' });
  for (const q of list) {
    const s = practiceStatus(state, set.id, q);
    rows.append(h('button', { type: 'button', class: 'row', 'data-st': s, onclick: () => startSession(list, list.indexOf(q)) },
      h('span', { class: 'st', 'aria-label': s === 'ok' ? 'Đúng' : s === 'bad' ? 'Sai' : 'Chưa làm' }, s === 'ok' ? '✓' : s === 'bad' ? '✗' : '○'),
      h('span', { class: 'tx', lang: 'ja' }, (q.stem_jp || q.choices[0].text_jp).replace(/＿＿ ＿＿ ★ ＿＿/g, '［★］').replace(/＿(.+?)＿/g, '［$1］').slice(0, 40)),
      h('span', { class: 'mo' }, q.mondai)));
  }
  app.append(list.length ? rows : h('p', { class: 'mock-note' }, 'Không có câu nào khớp bộ lọc.'));
}

function redoWrong() {
  const wrong = flat.questions.filter(q => practiceStatus(state, set.id, q) === 'bad');
  if (!wrong.length) return;
  resetWrong(state, set.id, wrong);
  save();
  startSession(wrong, 0);
}

function startSession(list, idx) {
  session = list.slice();
  sIdx = Math.min(Math.max(idx, 0), session.length - 1);
  renderSession();
}

function renderSession() {
  clear();
  const q = session[sIdx];
  if (!q) return practice();
  titleEl.textContent = `Phiên · ${sIdx + 1}/${session.length}`;
  backEl.href = '#'; backEl.textContent = '← Danh sách';
  backEl.onclick = e => { e.preventDefault(); backEl.onclick = null; practice(); };
  const ruby = state.prefs.ruby;
  const g = flat.groups.find(x => x.id === q.groupId);
  const given = practiceOf(state, set.id).answers[q.id];
  const pe = passageEl(g, ruby);
  app.append(h('div', { class: 'chips' }, h('button', { type: 'button', class: 'chip', 'aria-pressed': ruby ? 'true' : 'false', onclick: () => { state.prefs.ruby = !ruby; save(); renderSession(); } }, 'Furigana')));
  if (pe) {
    app.append(pe);
    if (given !== undefined && g.passage.passage_vi) app.append(h('details', { class: 'tr' }, h('summary', {}, 'Dịch đoạn văn'), h('p', {}, g.passage.passage_vi)));
  }
  app.append(questionCard(q, {
    mode: given === undefined ? 'exam' : 'answered', number: flat.questions.indexOf(q) + 1, given, ruby,
    onPick: given === undefined ? key => { answerPractice(state, set.id, q, key); save(); renderSession(); } : null,
    onRetry: given === undefined ? null : () => { delete practiceOf(state, set.id).answers[q.id]; save(); renderSession(); },
  }));
  foot.hidden = false;
  foot.replaceChildren(
    h('button', { type: 'button', class: 'mock-btn', disabled: sIdx === 0, onclick: () => { sIdx -= 1; renderSession(); scrollTo(0, 0); } }, '‹ Trước'),
    h('button', { type: 'button', class: 'mock-btn grow', onclick: () => { backEl.onclick = null; practice(); } }, 'Danh sách'),
    sIdx === session.length - 1
      ? h('button', { type: 'button', class: 'mock-btn primary', onclick: () => { backEl.onclick = null; practice(); } }, 'Xong')
      : h('button', { type: 'button', class: 'mock-btn', onclick: () => { sIdx += 1; renderSession(); scrollTo(0, 0); } }, 'Sau ›'));
}

/* ======================= boot ======================= */
async function boot() {
  try {
    const res = await fetch(dataUrl(set.file));
    if (!res.ok) throw new Error(String(res.status));
    flat = flatten(await res.json());
  } catch {
    app.append(h('p', { class: 'mock-note' }, 'Không tải được đề. Kiểm tra kết nối rồi tải lại trang.'));
    return;
  }
  const flush = () => {
    const att = state.attempts[set.id];
    if (mode === 'exam' && att && curSec && att.sections[curSec].status === 'running') { checkpoint(att.sections[curSec], Date.now()); save(); }
  };
  window.addEventListener('pagehide', flush);
  document.addEventListener('visibilitychange', () => { if (document.hidden) flush(); });
  if (mode === 'exam') examEntry();
  else if (mode === 'review') review();
  else if (mode === 'practice') practice();
  else home();
}
boot();
