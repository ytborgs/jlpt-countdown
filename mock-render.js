/** Mock JLPT N3 — DOM rendering shared by the written and listening pages. Text only (no innerHTML). */
import { MONDAI_NAMES, stemPieces } from './mock-core.js?v=83';

export function h(tag, attrs, ...kids) {
  const el = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs || {})) {
    if (v === false || v == null) continue;
    if (k === 'class') el.className = v;
    else if (k.startsWith('on')) el.addEventListener(k.slice(2), v);
    else if (k === 'text') el.textContent = v;
    else el.setAttribute(k, v === true ? '' : v);
  }
  for (const kid of kids.flat()) if (kid != null && kid !== false) el.append(kid.nodeType ? kid : document.createTextNode(String(kid)));
  return el;
}

/** Text with optional furigana. `segs` = ruby segments; falls back to plain `text`. */
export function inline(text, segs, ruby) {
  const frag = document.createDocumentFragment();
  const pieces = stemPieces(ruby && segs && segs.length ? segs : String(text));
  let host = frag;
  let uEl = null;
  for (const p of pieces) {
    if (p.type === 'blanks') {
      frag.append(h('span', { class: 'blanks', 'aria-label': '4 ô, ô ★ là ô thứ 3' }, h('i', {}, '1'), h('i', {}, '2'), h('i', { class: 'star' }, '★'), h('i', {}, '4')));
      continue;
    }
    const node = p.r ? h('ruby', {}, p.t, h('rt', {}, p.r)) : document.createTextNode(p.t);
    if (p.under) {
      if (!uEl) { uEl = h('u'); frag.append(uEl); }
      uEl.append(node);
    } else { uEl = null; frag.append(node); }
  }
  void host;
  return frag;
}

export function passageEl(group, ruby, opts = {}) {
  const p = group.passage;
  if (!p) return null;
  return h('div', { class: 'passage' }, p.title_jp ? h('span', { class: 'passage-title' }, p.title_jp) : null, inline(p.passage_jp, ruby ? p.passage_ruby : null, ruby));
}

export const choiceLabel = q => q.mondai === 'R7' && q.choices.length === 4 && /^[ＡＢＣＤ]$/.test(q.choices[0].text_jp) ? 'abcd' : 'num';

/**
 * Question card. mode 'exam': nothing but the stem and choices. mode 'answered': feedback + explanation.
 * opts: { number, given, ruby, flagged, onPick(key), onFlag(), onRetry() }
 */
export function questionCard(q, opts) {
  const answered = opts.mode === 'answered';
  const given = opts.given;
  const ok = given === q.correct_answer;
  const analysis = Object.fromEntries((q.choice_analyses || []).map(a => [a.key, a]));
  const head = h('div', { class: 'q-head' },
    opts.number != null ? h('span', { class: 'q-no' }, `Câu ${opts.number}`) : null,
    h('span', { class: 'q-tag' }, `${q.mondai} ${MONDAI_NAMES[q.mondai] || ''}`.trim()),
    opts.onFlag ? h('button', { type: 'button', class: 'q-flag', 'aria-pressed': opts.flagged ? 'true' : 'false', onclick: opts.onFlag }, opts.flagged ? '⚑ Đã đánh dấu' : '⚐ Đánh dấu') : null);
  const stem = q.stem_jp ? h('div', { class: 'q-stem', lang: 'ja' }, inline(q.stem_jp, q.stem_ruby, opts.ruby)) : null;
  const list = h('div', { class: 'choices', role: 'group', 'aria-label': 'Đáp án' });
  for (const c of q.choices) {
    const result = answered ? (c.key === q.correct_answer ? 'correct' : c.key === given ? 'wrong-picked' : null) : null;
    const reason = answered && analysis[c.key] ? h('span', { class: 'why' }, analysis[c.key].reason_vi) : null;
    const btn = h('button', {
      type: 'button', class: 'choice', 'data-result': result, 'aria-pressed': c.key === given ? 'true' : 'false', disabled: answered && !opts.onPick,
      onclick: () => opts.onPick && opts.onPick(c.key),
    }, h('span', { class: 'ck' }, c.key), h('span', { class: 'ct', lang: 'ja' }, inline(c.text_jp, c.text_ruby, opts.ruby), reason));
    if (answered) btn.setAttribute('aria-disabled', 'true');
    list.append(btn);
  }
  const wrap = h('section', { class: 'q', 'data-qid': q.id }, head, stem, list);
  if (answered) {
    const bits = [];
    bits.push(h('p', { class: 'verdict', 'data-ok': given === undefined ? '0' : ok ? '1' : '0' },
      given === undefined ? `Chưa trả lời · Đáp án đúng: ${q.correct_answer}` : ok ? '✓ Đúng' : `✗ Sai · Đáp án đúng: ${q.correct_answer}`));
    const ex = h('div', { class: 'explain' });
    if (q.completed_jp) ex.append(...[h('span', { class: 'lbl' }, 'Câu hoàn chỉnh'), h('p', { lang: 'ja' }, q.completed_jp), q.completed_vi ? h('p', {}, q.completed_vi) : null].filter(Boolean));
    if (q.translation_vi) ex.append(h('span', { class: 'lbl' }, 'Dịch'), h('p', {}, q.translation_vi));
    if (q.knowledge_points) ex.append(h('span', { class: 'lbl' }, 'Kiến thức'), h('p', { lang: 'ja' }, q.knowledge_points));
    if (q.tip_vi) ex.append(h('span', { class: 'lbl' }, 'Mẹo'), h('p', {}, q.tip_vi));
    bits.push(ex);
    if (opts.onRetry) bits.push(h('button', { type: 'button', class: 'mock-btn', onclick: opts.onRetry }, 'Làm lại câu này'));
    wrap.append(...bits);
  }
  return wrap;
}
