/** Mock JLPT N3 — pure logic (no DOM). Attempts live under their own storage key,
 *  so progress of the existing study sets is never read or written here. */

export const MOCK_KEY = 'jlpt-mock-v1';
export const DISCLAIMER = 'Đề luyện tự biên soạn theo xu hướng đề N3 2010–2026. Không phải đề chính thức của JEES và không dự đoán chắc chắn đề thi. Đáp án mới được soát nội bộ (self_checked), chưa có người bản ngữ duyệt.';

const WRITTEN_SECTIONS = (vocabMin, gramMin) => [
  { id: 'vocab', name: '文字・語彙', desc: 'Kanji, từ vựng (Mondai 1–5)', mondai: ['M1', 'M2', 'M3', 'M4', 'M5'], minutes: vocabMin },
  { id: 'gram', name: '文法・読解', desc: 'Ngữ pháp và đọc hiểu', mondai: ['G1', 'G2', 'G3', 'R4', 'R5', 'R6', 'R7'], minutes: gramMin },
];

/** Section times: the full mock follows the real N3 split (30 + 70 min);
 *  the mini mock scales it to its length (about 1 min per vocabulary question at 20, ~1.8 min for the rest). */
export const SETS = {
  'mock-n3-01': { id: 'mock-n3-01', file: 'mock-n3-01.json', title: 'Mock Test 01', sub: '73 câu', sections: WRITTEN_SECTIONS(30, 70) },
  'mini-mock-n3-01': { id: 'mini-mock-n3-01', file: 'mini-mock-n3-01.json', title: 'Mini Mock 01', sub: '40 câu trọng điểm', sections: WRITTEN_SECTIONS(20, 25) },
};
export const LISTENING_SETS = [
  { id: 'mock-n3-01-listening', file: 'mock-n3-01-listening.json', title: 'Mock 01 · nghe', count: 10 },
  { id: 'mini-mock-n3-01-listening', file: 'mini-mock-n3-01-listening.json', title: 'Mini 01 · nghe', count: 6 },
];
export const MONDAI_NAMES = {
  M1: '漢字読み', M2: '表記', M3: '文脈規定', M4: '言い換え', M5: '用法',
  G1: '文法形式', G2: '文の組み立て★', G3: '文章の文法',
  R4: '内容理解（短）', R5: '内容理解（中）', R6: '内容理解（長）', R7: '情報検索',
  L1: '課題理解', L2: 'ポイント理解', L3: '概要理解', L5: '即時応答',
};

export const record = value => value && typeof value === 'object' && !Array.isArray(value) ? value : {};

/** Flatten document → groups (a passage with its questions, or one standalone question). */
export function flatten(doc) {
  const groups = [];
  const questions = [];
  for (const item of doc.items || []) {
    if (item.item_kind === 'passage') {
      const qs = item.questions.map(q => ({ ...q, groupId: item.id }));
      groups.push({ id: item.id, mondai: item.mondai, passage: item, questions: qs });
      questions.push(...qs);
    } else {
      const q = { ...item, groupId: item.id };
      groups.push({ id: item.id, mondai: item.mondai, passage: null, questions: [q] });
      questions.push(q);
    }
  }
  return { groups, questions };
}

export const sectionOf = (set, mondai) => set.sections.find(s => s.mondai.includes(mondai)) || null;
export const groupsOfSection = (set, flat, sectionId) => {
  const s = set.sections.find(x => x.id === sectionId);
  return flat.groups.filter(g => s.mondai.includes(g.mondai));
};
export const questionsOfSection = (set, flat, sectionId) => groupsOfSection(set, flat, sectionId).flatMap(g => g.questions);

/* ---------------- exam attempt ---------------- */

export function createAttempt(set, now) {
  const sections = {};
  for (const s of set.sections) {
    sections[s.id] = { status: 'idle', limitMs: s.minutes * 60000, remainingMs: s.minutes * 60000, tickAt: 0, answers: {}, flags: [], result: null };
  }
  return { v: 1, setId: set.id, startedAt: now, finishedAt: null, sections };
}

export function startSection(att, sectionId, now) {
  const sec = att.sections[sectionId];
  if (sec.status === 'idle') { sec.status = 'running'; sec.tickAt = now; }
  return sec;
}

/** Remaining time of a running section at `now` (never negative). */
export function remainingMs(sec, now) {
  if (sec.status !== 'running') return sec.remainingMs;
  return Math.max(0, sec.remainingMs - Math.max(0, now - sec.tickAt));
}

/** Fold elapsed time into remainingMs (call before every save). */
export function checkpoint(sec, now) {
  if (sec.status !== 'running') return sec;
  sec.remainingMs = remainingMs(sec, now);
  sec.tickAt = now;
  return sec;
}

/** After a reload the clock restarts from the saved remaining time (time away is not counted). */
export function resumeSection(sec, now) {
  if (sec.status === 'running') sec.tickAt = now;
  return sec;
}

export const isExpired = (sec, now) => sec.status === 'running' && remainingMs(sec, now) <= 0;

export function setAnswer(sec, qid, key) {
  if (sec.status !== 'running') return false;
  sec.answers[qid] = String(key);
  return true;
}
export function toggleFlag(sec, qid) {
  if (sec.status !== 'running') return false;
  const i = sec.flags.indexOf(qid);
  if (i >= 0) sec.flags.splice(i, 1); else sec.flags.push(qid);
  return i < 0;
}
export const unansweredCount = (sec, questions) => questions.filter(q => !(q.id in sec.answers)).length;

export function gradeSection(sec, questions) {
  const byMondai = {};
  const wrongIds = [];
  let correct = 0;
  let answered = 0;
  for (const q of questions) {
    const m = byMondai[q.mondai] || (byMondai[q.mondai] = { correct: 0, total: 0 });
    m.total += 1;
    const given = sec.answers[q.id];
    if (given !== undefined) answered += 1;
    if (given === q.correct_answer) { correct += 1; m.correct += 1; } else wrongIds.push(q.id);
  }
  const total = questions.length;
  // Percent correct only. It is deliberately NOT converted to an official JLPT scaled score.
  return { correct, total, answered, unanswered: total - answered, percent: total ? Math.round(correct / total * 100) : 0, byMondai, wrongIds };
}

export function submitSection(sec, questions, now, reason = 'manual') {
  if (sec.status === 'done') return sec.result;
  checkpoint(sec, now);
  sec.status = 'done';
  sec.result = { ...gradeSection(sec, questions), reason, submittedAt: now, usedMs: sec.limitMs - sec.remainingMs };
  return sec.result;
}

export const attemptDone = att => Object.values(att.sections).every(s => s.status === 'done');
export const currentSectionId = (set, att) => (set.sections.find(s => att.sections[s.id].status !== 'done') || {}).id || null;

/* ---------------- persistence ---------------- */

export function emptyState() { return { v: 1, attempts: {}, practice: {}, listening: {}, prefs: { ruby: true } }; }

export function loadState(storage) {
  try {
    const raw = JSON.parse(storage.getItem(MOCK_KEY) || 'null');
    const s = record(raw);
    return { ...emptyState(), v: 1, attempts: record(s.attempts), practice: record(s.practice), listening: record(s.listening), prefs: { ruby: true, ...record(s.prefs) } };
  } catch { return emptyState(); }
}
export function saveState(storage, state) {
  try { storage.setItem(MOCK_KEY, JSON.stringify(state)); return true; } catch { return false; }
}

/** Drop saved answers that point at ids no longer in the document (keeps old saves safe after content updates). */
export function pruneAttempt(att, questions) {
  const ids = new Set(questions.map(q => q.id));
  for (const sec of Object.values(att.sections)) {
    for (const id of Object.keys(sec.answers)) if (!ids.has(id)) delete sec.answers[id];
    sec.flags = sec.flags.filter(id => ids.has(id));
  }
  return att;
}

/* ---------------- practice / listening ---------------- */

export const practiceOf = (state, setId) => state.practice[setId] || (state.practice[setId] = { answers: {} });
export function answerPractice(state, setId, q, key) {
  const p = practiceOf(state, setId);
  p.answers[q.id] = String(key);
  return String(key) === q.correct_answer;
}
export const practiceStatus = (state, setId, q) => {
  const g = practiceOf(state, setId).answers[q.id];
  return g === undefined ? 'new' : g === q.correct_answer ? 'ok' : 'bad';
};
export function resetWrong(state, setId, questions) {
  const p = practiceOf(state, setId);
  let n = 0;
  for (const q of questions) if (p.answers[q.id] !== undefined && p.answers[q.id] !== q.correct_answer) { delete p.answers[q.id]; n += 1; }
  return n;
}
export function filterQuestions(state, setId, questions, filter, mondai) {
  return questions.filter(q => (mondai === 'all' || q.mondai === mondai) && (filter === 'all' || practiceStatus(state, setId, q) === filter));
}

/** `10:05`; never negative. */
export const fmtClock = ms => {
  const s = Math.ceil(Math.max(0, ms) / 1000);
  return `${String(Math.floor(s / 60)).padStart(2, '0')}:${String(s % 60).padStart(2, '0')}`;
};

/** Split `＿…＿` (underline) and the ★ blank row into render tokens. */
export function stemTokens(text) {
  const out = [];
  const re = /＿(?!＿)([^＿]+)＿|＿＿ ＿＿ ★ ＿＿/g;
  let pos = 0;
  let m;
  while ((m = re.exec(text))) {
    if (m.index > pos) out.push({ type: 'text', text: text.slice(pos, m.index) });
    out.push(m[1] !== undefined ? { type: 'under', text: m[1] } : { type: 'blanks' });
    pos = m.index + m[0].length;
  }
  if (pos < text.length) out.push({ type: 'text', text: text.slice(pos) });
  return out;
}

/** Ruby segments (or one plain string) → render pieces. Underline spans may cross segments (M4). */
export function stemPieces(textOrSegs) {
  const segs = typeof textOrSegs === 'string' ? [{ t: textOrSegs }] : textOrSegs;
  const out = [];
  let under = false;
  for (const seg of segs) {
    const parts = String(seg.t).split(/(＿＿ ＿＿ ★ ＿＿|＿)/);
    for (const p of parts) {
      if (p === '') continue;
      if (p === '＿＿ ＿＿ ★ ＿＿') out.push({ type: 'blanks' });
      else if (p === '＿') under = !under;
      else out.push({ type: 'seg', t: p, r: parts.length === 1 ? seg.r : undefined, under });
    }
  }
  return out;
}
