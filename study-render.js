/** Study DOM builders and search helpers. */

import { createGrammarCard, createRubyText } from './grammar.js?v=83';
import { topicCatalogProgress } from './study-storage.js?v=83';
import { hasAnswer, answerKeys, isCorrectAnswer } from './study-session.js?v=83';

export const el = (tag, value = '', className = '', lang) => {
  const node = document.createElement(tag);
  node.textContent = value;
  node.className = className;
  if (lang) node.lang = lang;
  return node;
};

const normalize = value => String(value).normalize('NFKC').toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/đ/g, 'd');
const searchable = value => Array.isArray(value)
  ? value.map(searchable).join(' ')
  : value && typeof value === 'object'
    ? Object.entries(value).filter(([key]) => !/^(source|content_source|verify_reason|id|knowledge_id|ai_extra|ruby_source|group|gradable|path|correct_order|correct_answer|correct_answers|completed_jp|completed_vi|grammar_points|explanation|star_contract|producer|verify_reason)$/.test(key)).map(([, v]) => searchable(v)).join(' ')
    : typeof value === 'string' ? value : '';

export const filterStudy = (items, query) =>
  items.filter(item => normalize(searchable(item)).includes(normalize(query.trim())));

// Scope presentation cleanup to pre-exam materials; preserve source metadata.
const examPrepId = id => /^(?:grammar-day-4|final-review|kanji-day-1|vocab-day-2|usage-day-3|synonym-day-3)(?:-|$)/.test(String(id || ''));
const examPrepItem = item => examPrepId(item.id);

// Source annotations are not pedagogical explanations.
const isSourceAnnotation = line => /^(?:Câu luyện(?: tập)? biên soạn|Câu viết mới \(không dùng nguyên văn đề\)|Tham chiếu (?:lịch sử|kiến thức)|Nguồn(?: đáp án)?[: ]|Không chấm theo key|Đáp án (?:dự kiến|theo HTML)|Chưa có người review|Đề (?:in|thiếu)|Phương án \d+ in sai|Cụm .+ có vẻ thiếu chữ|.+ có vẻ in sai)/i.test(line.trim());

export const learningExplanation = item => {
  const value = String(item.explanation || '');
  if (!examPrepItem(item)) return value;
  return value.split('\n').map(line => line
    .replace(/^Câu luyện biên soạn \(không phải đề gốc\) · /, '')
    .replace(/^Câu luyện tập biên soạn \(không phải đề gốc\)\.\s*(?:Câu viết mới \(không dùng nguyên văn đề\);\s*)?/, '')
    .replace(/^Đáp án theo tài liệu:/, 'Đáp án:'))
    .filter(line => !isSourceAnnotation(line))
    .join('\n').trim();
};
export const learningReason = (item, row) => {
  const reason = String(row.reason_vi || '');
  if (!examPrepItem(item)) return reason;
  return reason.replace(/^(?:Được đánh dấu (?:✓|đúng) trong tài liệu\.|Không được đánh dấu là đáp án trong tài liệu\.|Không phải đáp án trong tài liệu\.)\s*/, '').trim();
};

export const topicNotice = topic =>
  (examPrepId(topic.id) ? '' : (topic.notice || '')).replace(/(?:Cần )?UI type=reading(?: \(xem PROMPT\))?\.\s*/g, '');

/** Pull sentence gloss from structured field or explanation text. */
export function sentenceGloss(item) {
  const direct = (item.stem_gloss_vi || item.question_trans || '').trim();
  if (direct) return direct;
  const match = String(item.explanation || '').match(/^Dịch:\s*(.+)$/m);
  return match ? match[1].trim() : '';
}

/** One-line tip for quick reveal (not the full modal detail). */
export function quickExplanation(item) {
  const notes = Array.isArray(item.source_notes)
    ? item.source_notes.map(note => String(note || '').trim()).filter(Boolean)
    : [];
  if (!examPrepItem(item) && notes.length) return notes[0];
  const lines = learningExplanation(item)
    .split('\n')
    .map(line => line.trim())
    .filter(Boolean)
    .filter(line => !/^(Đáp án theo tài liệu|Đáp án:|Câu:|Dịch:|Câu hoàn chỉnh:|Từ:|Nghĩa:)/.test(line));
  if (examPrepItem(item)) {
    const correct = (item.choice_analyses || []).find(row => row.status === 'correct');
    const reason = correct ? learningReason(item, correct) : '';
    const usefulNotes = notes.filter(note => !isSourceAnnotation(note));
    const candidates = /^(?:final-review|grammar-day-4)-/.test(item.id)
      ? [reason, ...usefulNotes, ...lines]
      : [...usefulNotes, ...lines, reason];
    return candidates.find(line => line && !isSourceAnnotation(line)) || '';
  }
  return lines[0] || '';
}

const canInlineRuby = (jp, reading) => {
  if (!jp || !reading || reading === jp) return false;
  // Whole-sentence ruby (usage MCQ legacy) collapses and overlaps on wrap.
  if (jp.length > 18 || /[。、]/.test(jp) || reading.length > 24) return false;
  return !/[\u3400-\u9fff々]/.test(reading);
};

/** Source-backed answer facts, mounted only after a graded selection. */
export function createAnswerSummary(item) {
  if (!hasAnswer(item)) return null;
  const answers = (item.choices || []).filter(choice => isCorrectAnswer(item, choice.key));
  if (!answers.length) return null;
  const detailsByKey = Object.fromEntries(
    (Array.isArray(item.answer_details) ? item.answer_details : [])
      .filter(row => row && row.key != null)
      .map(row => [String(row.key), row])
  );
  const analysisByKey = Object.fromEntries(
    (Array.isArray(item.choice_analyses) ? item.choice_analyses : [])
      .filter(row => row && row.key != null)
      .map(row => [String(row.key), row])
  );
  const summary = el('div', '', 'study-answer-summary');
  summary.append(el('p', 'Đáp án đúng', 'study-answer-label'));
  const seen = new Set();
  let sentenceFromChoice = '';
  for (const choice of answers) {
    const key = String(choice.key);
    const detail = detailsByKey[key] || {};
    const analysis = analysisByKey[key] || {};
    const jp = (detail.kanji_jp || choice.text_jp || '').trim();
    const reading = (detail.reading || '').trim();
    const hanViet = (detail.han_viet || '').trim();
    const meaning = (detail.meaning_vi || analysis.meaning_vi || item.meaning_vi || '').trim();
    const meaningEn = (detail.meaning_en || analysis.meaning_en || item.meaning_en || '').trim();
    if (!sentenceFromChoice) {
      sentenceFromChoice = (detail.example_vi || analysis.meaning_vi || '').trim();
    }
    const signature = JSON.stringify([key, jp, reading, hanViet, meaning, meaningEn]);
    if (seen.has(signature)) continue;
    seen.add(signature);
    const head = el('p', '', 'study-answer-head');
    head.append(el('span', key + '. ', 'study-answer-key'));
    if (canInlineRuby(jp, reading)) {
      head.append(createRubyText('span', jp || key, [{ text: jp, reading }], 'study-answer-word'));
    } else {
      head.append(el('span', jp || key, 'study-answer-word', 'ja'));
    }
    summary.append(head);
    const facts = el('dl', '', 'study-answer-facts');
    for (const [label, value, lang] of [
      ['Cách đọc', reading, 'ja'],
      ['Hán–Việt', hanViet],
      ['Nghĩa', meaning],
      ['English', meaningEn, 'en'],
    ]) {
      if (value) facts.append(el('dt', label), el('dd', value, '', lang));
    }
    if (facts.childNodes.length) summary.append(facts);
  }
  // Usage MCQ: stem_gloss is the word sense; sentence translation lives on the correct choice.
  const gloss = item.subtype === 'usage_mcq'
    ? (sentenceFromChoice || '')
    : sentenceGloss(item);
  const tip = quickExplanation(item);
  if (gloss || tip) {
    const extra = el('dl', '', 'study-answer-facts study-answer-extra');
    if (gloss && gloss !== tip) {
      extra.append(el('dt', item.subtype === 'usage_mcq' ? 'Dịch đáp án' : 'Dịch câu'), el('dd', gloss));
    }
    if (tip) {
      extra.append(el('dt', 'Giải thích'), el('dd', tip));
    }
    const origin = String(item.answer_source || '').trim();
    const hist = String(item.historical_answer_source || '').trim();
    if (!examPrepItem(item) && (origin === 'ai_compiled' || hist)) {
      const bits = [];
      if (origin === 'ai_compiled') bits.push('Câu luyện biên soạn (ai_compiled)');
      if (hist) bits.push(`Đáp án gốc tham khảo: ${hist}`);
      extra.append(el('dt', 'Nguồn đáp án'), el('dd', bits.join(' · ')));
    }
    if (extra.childNodes.length) summary.append(extra);
  }
  return summary;
}

export function createTopicCard(topic, opts = {}) {
  const link = el('a', '', 'grammar-card study-topic');
  link.href = '#' + topic.id;
  link.addEventListener('click', () => {
    try {
      if (opts.packReturn) {
        sessionStorage.setItem('jlpt-study-pack-return', JSON.stringify({
          topicId: topic.id,
          returnHash: opts.packReturn,
        }));
      } else {
        sessionStorage.removeItem('jlpt-study-pack-return');
      }
    } catch { /* ignore */ }
  });
  const progress = topicCatalogProgress(topic);
  const meta = el('div', '', 'study-topic-meta');
  meta.append(el('span', topic.count + ' ' + topic.unit, 'grammar-number'));
  const chip = el('span', progress.text, 'study-topic-progress study-topic-progress-' + progress.kind);
  chip.setAttribute('aria-label', 'Tiến độ: ' + progress.text);
  meta.append(chip);
  link.append(meta, el('h2', topic.title), el('p', topic.description));
  if (opts.folderLabel) link.append(el('small', 'Trong thư mục: ' + opts.folderLabel, 'study-pack-folder-hint'));
  if (topicNotice(topic)) link.append(el('small', topicNotice(topic)));
  if (progress.kind !== 'idle') {
    const bar = el('div', '', 'study-topic-bar');
    bar.setAttribute('role', 'progressbar');
    bar.setAttribute('aria-valuemin', '0');
    bar.setAttribute('aria-valuemax', '100');
    bar.setAttribute('aria-valuenow', String(Math.round(progress.ratio * 100)));
    bar.setAttribute('aria-label', progress.text);
    const fill = el('span', '', 'study-topic-bar-fill');
    fill.style.width = Math.min(100, Math.round(progress.ratio * 100)) + '%';
    bar.append(fill);
    link.append(bar);
  }
  link.append(el('span', 'Mở tài liệu →', 'study-open'));
  return link;
}

export function createCollectionCard(collection) {
  const link = el('a', '', 'grammar-card study-topic study-collection-card');
  link.href = '#pack/' + collection.id;
  const ready = (collection.folders || []).reduce((n, folder) => n + (folder.topicIds || []).length, 0);
  const meta = el('div', '', 'study-topic-meta');
  meta.append(el('span', (collection.folders || []).length + ' thư mục', 'grammar-number'));
  meta.append(el('span', ready ? (ready + ' bộ đã gắn') : 'Đang chuẩn bị', 'study-topic-progress study-topic-progress-idle'));
  link.append(
    meta,
    el('h2', collection.title),
    el('p', collection.description || 'Mở theo thư mục tài liệu tổng hợp.'),
    el('span', 'Mở bộ sưu tập →', 'study-open'),
  );
  return link;
}

export function createFolderCard(collection, folder) {
  const link = el('a', '', 'grammar-card study-topic study-folder-card');
  link.href = '#pack/' + collection.id + '/' + folder.id;
  const count = (folder.topicIds || []).length;
  const meta = el('div', '', 'study-topic-meta');
  meta.append(el('span', count + ' bộ tài liệu', 'grammar-number'));
  if (!count) meta.append(el('span', 'Chưa có bài', 'study-topic-progress study-topic-progress-idle'));
  link.append(
    meta,
    el('h2', folder.title),
    el('p', count ? 'Mở danh sách bộ trong thư mục này.' : 'Nội dung đang được chuẩn bị.'),
    el('span', count ? 'Mở thư mục →' : 'Xem thư mục →', 'study-open'),
  );
  return link;
}

const addKnownToggle = (card, item, state) => {
  if (!state || item.type === 'practice') return card;
  const button = el('button', 'Đã thuộc', 'study-known');
  button.type = 'button';
  const update = () => {
    const known = state.known.has(item.id);
    button.setAttribute('aria-pressed', String(known));
    button.title = known ? 'Đánh dấu chưa thuộc' : 'Đánh dấu đã thuộc';
    card.dataset.known = String(known);
  };
  button.addEventListener('click', () => {
    const next = !state.known.has(item.id);
    if (next) state.known.add(item.id);
    else state.known.delete(item.id);
    update(); state.onChange(item.id, next);
  });
  update(); card.append(button);
  return card;
};

export function openStudyExplanation(detail, index, trigger) {
  const dialog = document.getElementById('study-explanation-dialog');
  if (!dialog || dialog.open) return;
  const title = document.getElementById('study-explanation-title');
  const content = document.getElementById('study-explanation-content');
  title.textContent = 'Giải thích đáp án · Câu ' + (index + 1);
  content.replaceChildren(...[...detail.childNodes].map(node => node.cloneNode(true)));
  dialog.addEventListener('close', () => {
    content.replaceChildren();
    if (trigger.isConnected) trigger.focus();
  }, { once: true });
  dialog.showModal();
  content.scrollTop = 0;
}

export const createPracticeStem = (value, segments, target, hideTargetReading = false) => {
  const start = target ? value.indexOf(target) : -1;
  // A reading question must not reveal the underlined answer. Work on a copy
  // and remove readings only from segments overlapping that target.
  if (hideTargetReading && start >= 0 && Array.isArray(segments) &&
      segments.every(segment => segment && typeof segment.text === 'string') &&
      segments.map(segment => segment.text).join('') === value) {
    let offset = 0;
    segments = segments.map(segment => {
      const from = offset;
      offset += segment.text.length;
      return from < start + target.length && offset > start ? { text: segment.text } : segment;
    });
  }
  return markRubyTarget(createRubyText('p', value, segments, 'study-stem'), value, target);
};

/** Render stem blanks + ★ slots without revealing order/answers. */
export const createStarStem = (stemJp, starPosition) => {
  const p = el('p', '', 'study-stem study-star-stem');
  p.lang = 'ja';
  const text = String(stemJp || '');
  const re = /＿★＿|＿＿|★/g;
  let last = 0;
  let slot = 0;
  let match;
  while ((match = re.exec(text))) {
    if (match.index > last) p.append(document.createTextNode(text.slice(last, match.index)));
    slot += 1;
    const isStar = match[0].includes('★');
    const slotEl = el('span', isStar ? '★' : '＿＿', 'study-star-slot' + (isStar ? ' is-star' : ''));
    slotEl.dataset.slot = String(slot);
    if (isStar) {
      slotEl.setAttribute('aria-label', `Vị trí sao · ô ${slot}`);
      if (starPosition != null && Number(starPosition) !== slot) {
        // Keep visual ★ from source; do not move it for whitespace quirks.
        slotEl.dataset.starSource = 'stem';
      }
    } else {
      slotEl.setAttribute('aria-label', `Ô trống ${slot}`);
    }
    p.append(slotEl);
    last = match.index + match[0].length;
  }
  if (last < text.length) p.append(document.createTextNode(text.slice(last)));
  return p;
};

export const buildStarExplanationNodes = (item, selectedKey) => {
  const byKey = Object.fromEntries((item.choices || []).map(choice => [String(choice.key), choice.text_jp]));
  const answerKey = String(item.correct_answer);
  const order = Array.isArray(item.correct_order) ? item.correct_order.map(String) : [];
  const nodes = [el('h4', 'Chi tiết sắp xếp ★')];
  nodes.push(el('p', `Đáp án tại ★: ${answerKey}. ${byKey[answerKey] || ''}`.trim(), 'study-explain-summary'));
  if (order.length) {
    nodes.push(el('p', `Thứ tự đầy đủ: ${order.join(' → ')}.`, 'study-star-order'));
    if (item.star_position != null) {
      nodes.push(el(
        'p',
        `★ nằm ở vị trí ${item.star_position} trong bốn ô → phương án ${order[item.star_position - 1] || answerKey}.`,
        'study-star-position-note'
      ));
    }
  }
  if (selectedKey != null) {
    nodes.push(el('p', `Bạn chọn: ${selectedKey}. ${byKey[String(selectedKey)] || ''}`.trim(), 'study-explain-choice-line'));
  }
  if (item.completed_jp) {
    nodes.push(el('h4', 'Câu hoàn chỉnh'));
    const completed = Array.isArray(item.completed_ruby)
      ? createRubyText('p', item.completed_jp, item.completed_ruby, 'study-explain-completed')
      : el('p', item.completed_jp, 'study-explain-completed', 'ja');
    nodes.push(completed);
  }
  if (item.completed_vi) {
    nodes.push(el('p', item.completed_vi, 'study-explain-vi'));
  }
  const points = Array.isArray(item.grammar_points) ? item.grammar_points : [];
  if (points.length) {
    nodes.push(el('h4', 'Ngữ pháp trọng điểm'));
    const list = el('ul', '', 'study-explain-list study-star-grammar');
    for (const point of points) {
      if (!point || typeof point !== 'object') continue;
      const li = el('li', '', 'study-explain-item');
      li.append(el('strong', point.pattern || 'Mẫu', '', 'ja'));
      if (point.structure) li.append(el('p', 'Kết hợp: ' + point.structure));
      if (point.meaning) li.append(el('p', 'Ý nghĩa: ' + point.meaning));
      if (point.notes) li.append(el('p', point.notes));
      list.append(li);
    }
    nodes.push(list);
  }
  const reasons = (Array.isArray(item.choice_analyses) ? item.choice_analyses : []).filter(row => row?.reason_vi);
  if (reasons.length) {
    nodes.push(el('h4', 'Vị trí từng phương án'));
    const list = el('ul', '', 'study-explain-list');
    for (const row of reasons) {
      const li = el('li', '', 'study-explain-item' + (row.status === 'correct' ? ' study-explain-correct' : ''));
      li.append(el('strong', row.key + '. ' + row.text_jp, '', 'ja'), el('p', learningReason(item, row)));
      list.append(li);
    }
    nodes.push(list);
  }
  if (learningExplanation(item)) {
    nodes.push(el('h4', 'Ghi chú'));
    nodes.push(el('p', learningExplanation(item), 'study-explain-summary'));
  }
  return nodes;
};

const markRubyTarget = (element, value, target, className = '') => {
  const start = target ? value.indexOf(target) : -1;
  if (start < 0) return element;
  const end = start + target.length;
  const textNodes = [];
  const collect = node => {
    if (node.nodeType === 3) { textNodes.push(node); return; }
    // Readings and ruby fallback punctuation are not part of the base sentence.
    if (node.localName === 'rt' || node.localName === 'rp') return;
    for (const child of node.childNodes) collect(child);
  };
  collect(element);
  let offset = 0;
  for (const node of textNodes) {
    const text = node.textContent;
    const from = Math.max(0, start - offset);
    const to = Math.min(text.length, end - offset);
    if (from < to) {
      const parts = [];
      if (from) parts.push(document.createTextNode(text.slice(0, from)));
      parts.push(el('mark', text.slice(from, to), className));
      if (to < text.length) parts.push(document.createTextNode(text.slice(to)));
      node.replaceWith(...parts);
    }
    offset += text.length;
  }
  return element;
};

export const highlightTargetInExample = (value, segments, target, type) => {
  const cleaned = String(target || '').replace(/（[^）]*）|\([^)]*\)/g, '').trim();
  const core = part => part.replace(/^[AＡ]\s*|\s*[BＢ]$/g, '').trim();
  const exact = core(cleaned.replace(/[～〜]/g, ''));
  const alternatives = cleaned.split(/[～〜・／/]/).map(core).filter(Boolean);
  const candidates = [exact, ...alternatives];
  if (type === 'vocabulary') {
    // Keep the kanji stem visible for inflected idioms, without inventing readings.
    for (const part of [...candidates]) {
      if (part.includes('が')) candidates.push(part.replace('が', 'の'));
      if (/[\p{Script=Han}々]/u.test(part)) {
        const stem = part.endsWith('する') ? part.slice(0, -2) + 'し' : /[うくぐすつぬぶむる]$/.test(part) ? part.slice(0, -1) : '';
        if (stem.length >= 3) candidates.push(stem);
      }
    }
  }
  const matched = candidates.find(candidate => candidate && value.includes(candidate));
  const example = createRubyText('p', value, segments, 'grammar-example study-example-jp');
  return markRubyTarget(example, value, matched, 'study-target');
};

/** Keep counts in their original units; do not infer probabilities. */
export function grammarExamStatsText(stats) {
  const count = key => Number.isInteger(stats[key]) && stats[key] >= 0 ? stats[key] : null;
  const strict = count('n_exams_tested_strict');
  const tested = count('n_exams_tested');
  const distractor = count('n_distractor');
  const last = String(stats.last_tested || '').match(/^(\d{4})-T(07|12)$/);
  const lines = [];
  const exams = (Array.isArray(stats.tested_exams) ? stats.tested_exams : []).map(e => {
    const m = /^(\d{4})-T(07|12)$/.exec(String(e));
    return m ? 'T' + Number(m[2]) + '/' + m[1] : '';
  }).filter(Boolean);
  if (exams.length) lines.push('Được hỏi trực tiếp ở: N3: ' + exams.join(', '));
  if (strict !== null) lines.push('Số kỳ được nhận diện là hỏi trực tiếp: ' + strict + '/32');
  if (tested !== null) lines.push('Số kỳ có mẫu trong đáp án đúng (tiêu chí rộng hơn): ' + tested + '/32');
  if (distractor !== null) lines.push('Số lần xuất hiện trong phương án sai: ' + distractor);
  if (last) lines.push('Kỳ gần nhất theo thống kê: tháng ' + Number(last[2]) + '/' + last[1]);
  return {
    summary: strict !== null ? 'Trọng điểm · Được hỏi trực tiếp trong ' + strict + ' kỳ' : lines.length ? 'Thống kê các kỳ thi' : '',
    lines
  };
}

export function createStudyCard(item, index, selections = new Map(), onSelect = () => {}, knownState) {
  // The answer edition retains type=tips but supplies the complete grammar schema.
  const grammarTip = item.type === 'tips' && item.subtype === 'exam_tip_grammar' &&
    ['pattern', 'meaning', 'structure', 'usage', 'example_jp', 'example_vi'].every(key => typeof item[key] === 'string');
  if (item.type === 'grammar' || grammarTip) {
    const card = createGrammarCard(item);
    card.querySelector('.grammar-number').textContent = 'MẪU ' + (index + 1);
    const stats = item.exam_stats;
    if (stats && typeof stats === 'object') {
      const info = grammarExamStatsText(stats);
      if (info.summary) {
        const details = el('details', '', 'grammar-exam-stats');
        details.append(el('summary', info.summary));
        const list = el('ul', '', 'grammar-exam-stats-list');
        for (const line of info.lines) list.append(el('li', line));
        details.append(list, el('p', 'Thống kê từ dữ liệu phân tích 32 kỳ, mang tính tham khảo; các nhóm có thể chồng lặp.', 'grammar-exam-stats-note'));
        card.insertBefore(details, card.querySelector('.grammar-structure'));
      }
    }
    if (item.content_source_label && !examPrepItem(item)) {
      const pending = item.review_status === 'ai_reviewed_pending_human' ? ' · Chưa có người review' : '';
      card.querySelector('.grammar-detail-content')?.append(el('p', 'Nguồn: ' + item.content_source_label + pending, 'grammar-source'));
    }
    return addKnownToggle(card, item, knownState);
  }
  const card = el('article', '', 'grammar-card study-card');
  card.append(el('span', (item.type === 'practice' ? 'CÂU ' : 'MỤC ') + (index + 1), 'grammar-number'));
  if (item.type === 'kanji') {
    card.append(el('h2', item.kanji, 'study-kanji', 'ja'));
    const dl = el('dl');
    for (const [label, value, lang] of [['Hán Việt', item.han_viet], ['Ý nghĩa', item.meaning_vi], ['Âm On', item.on_yomi, 'ja'], ['Âm Kun', item.kun_yomi, 'ja'], ['Chữ dễ nhầm', item.confusable?.join(' · '), 'ja']]) {
      if (value) dl.append(el('dt', label), el('dd', value, '', lang));
    }
    card.append(dl);
  } else if (item.type === 'vocabulary') {
    const lemma = item.lemma_jp || item.example_jp || '';
    card.append(createRubyText('h2', lemma, item.lemma_ruby, 'study-word'));
    const hasRuby = Array.isArray(item.lemma_ruby) && item.lemma_ruby.map(segment => segment.text).join('') === lemma;
    if (!hasRuby && item.reading) card.append(el('p', item.reading, '', 'ja'));
    const voice = item.ai_extra?.voice_vi || ({ intransitive: 'tự động từ', transitive: 'tha động từ' })[item.voice] || item.voice;
    const verbInfo = [item.particle, voice].filter(Boolean).join(' / ');
    if (verbInfo) card.append(el('p', verbInfo, 'study-verb-info'));
    if (item.collocates_with) card.append(el('p', item.collocates_with, 'study-collocation', 'ja'));
    if (item.meaning_vi) card.append(el('p', item.meaning_vi));
    if (item.example_jp) card.append(highlightTargetInExample(item.example_jp, item.example_ruby, item.connector_jp || item.lemma_jp, item.type));
    if (item.example_vi) card.append(el('p', item.example_vi, 'study-example-vi'));
  } else if (item.type === 'reading') {
    card.append(createRubyText('h2', item.connector_jp || '', item.connector_ruby, 'study-connector'));
    if (item.section) card.append(el('small', item.section, 'study-section'));
    if (item.meaning_vi) card.append(el('p', item.meaning_vi));
    if (item.example_jp) card.append(highlightTargetInExample(item.example_jp, item.example_ruby, item.connector_jp || item.lemma_jp, item.type));
  } else if (item.type === 'tips') {
    card.append(el('h2', item.label || item.title || 'Ghi chú ôn tập', 'study-connector'));
    const hasBody = typeof item.body === 'string' && item.body.trim().length > 0;
    card.append(el('p', hasBody ? item.body : 'Nội dung đang đối chiếu từ PDF', 'study-tip-body'));
    if (!hasBody) card.append(el('span', 'Cần đối chiếu', 'study-badge'));
  } else if (item.type === 'practice') {
    const isStar = item.subtype === 'star_rearrange';
    if (item.subtype) card.dataset.subtype = item.subtype;
    const resultBadge = el('span', '', 'study-result');
    resultBadge.hidden = true;
    card.append(resultBadge);
    const questionContent = el('div', '', 'study-question-content');
    const stemText = item.stem_jp || item.lemma_jp || '';
    const stemRuby = item.stem_ruby || (!item.stem_jp ? item.lemma_ruby : undefined);
    if (item.subtype === 'reading_comprehension_mcq' && item.passage_jp) {
      const passage = el('div', '', 'study-passage');
      passage.tabIndex = 0;
      passage.setAttribute('role', 'region');
      passage.setAttribute('aria-label', 'Bài đọc');
      passage.append(el('p', item.passage_jp, 'study-passage-body', 'ja'));
      if (item.passage_source) passage.append(el('small', item.passage_source, 'study-section'));
      questionContent.append(passage);
    }
    if (isStar) {
      questionContent.append(createStarStem(stemText, item.star_position));
      questionContent.append(el('p', 'Chọn phương án nằm ở vị trí ★.', 'study-star-hint'));
      if (item.section && item.exam_q_no != null) {
        questionContent.append(el('small', `Phần ${item.section} · Câu nguồn ${item.exam_q_no}`, 'study-section'));
      }
    } else {
      questionContent.append(createPracticeStem(stemText, stemRuby, item.target, item.subtype === 'kanji_reading_mcq'));
    }
    card.append(questionContent);
    const options = el('div', '', 'study-options');
    options.setAttribute('role', 'group');
    options.setAttribute('aria-label', 'Lựa chọn cho câu ' + (index + 1));
    const feedback = el('p', '', 'study-feedback');
    feedback.setAttribute('role', 'status');
    const answerSummary = el('div', '', 'study-answer-reveal');
    answerSummary.hidden = true;
    const detail = el('section', '', 'study-explain');
    detail.setAttribute('aria-label', 'Chi tiết giải thích đáp án');
    detail.hidden = true;
    const detailToggle = el('button', 'Xem giải thích', 'study-explain-toggle');
    detailToggle.type = 'button';
    detailToggle.hidden = true;
    detailToggle.setAttribute('aria-haspopup', 'dialog');
    detailToggle.setAttribute('aria-controls', 'study-explanation-dialog');
    detailToggle.addEventListener('click', () => openStudyExplanation(detail, index, detailToggle));
    const showExplanation = selectedKey => {
      if (isStar) {
        const content = buildStarExplanationNodes(item, selectedKey);
        detail.replaceChildren(...content);
        detailToggle.hidden = content.length <= 1;
        return;
      }
      const content = [el('h4', 'Chi tiết')];
      if (learningExplanation(item)) content.push(el('p', learningExplanation(item), 'study-explain-summary'));
      const rows = Array.isArray(item.choice_analyses) ? [...item.choice_analyses] : [];
      rows.sort((a, b) => String(a.key).localeCompare(String(b.key), 'en', { numeric: true }));
      if (rows.length) {
        const list = el('ul', '', 'study-explain-list');
        for (const row of rows) {
          const statusClass = ['correct', 'wrong'].includes(row.status) ? ' study-explain-' + row.status : '';
          const selected = String(row.key) === selectedKey;
          const li = el('li', '', 'study-explain-item' + statusClass + (selected ? ' study-explain-selected' : ''));
          const heading = el('strong');
          heading.append(el('span', row.key + '. ' + row.text_jp, '', 'ja'));
          if (row.meaning_vi) heading.append(el('span', ' — ' + row.meaning_vi));
          li.append(heading);
          if (selected) li.append(el('small', 'Bạn chọn', 'study-explain-choice'));
          if (learningReason(item, row)) li.append(el('p', learningReason(item, row)));
          list.append(li);
        }
        content.push(list);
      }
      detail.replaceChildren(...content);
      detailToggle.hidden = !item.explanation && !rows.length;
    };
    const keyed = hasAnswer(item);
    if (!keyed) questionContent.append(el('small', 'Chưa có đáp án · Chọn để tự ôn, không chấm điểm.', 'study-ungraded-notice'));
    let restoring = false;
    for (const choice of item.choices) {
      const button = el('button', choice.key + '. ' + choice.text_jp, 'study-option', 'ja');
      button.type = 'button';
      button.dataset.key = String(choice.key);
      button.setAttribute('aria-pressed', 'false');
      button.addEventListener('click', () => {
        selections.set(item.id, String(choice.key));
        for (const other of options.children) { other.setAttribute('aria-pressed', 'false'); delete other.dataset.result; }
        button.setAttribute('aria-pressed', 'true');
        if (!keyed) {
          feedback.dataset.state = 'neutral';
          feedback.textContent = 'Đã chọn ' + choice.key + '. Tài liệu chưa cung cấp đáp án để đối chiếu.';
          if (!restoring) onSelect(item, String(choice.key));
          return;
        }
        const answers = item.choices.filter(option => isCorrectAnswer(item, option.key));
        const correct = isCorrectAnswer(item, choice.key);
        button.dataset.result = correct ? 'correct' : 'incorrect';
        if (!correct) {
          for (const other of options.children) {
            if (answerKeys(item).includes(other.dataset.key)) other.dataset.result = 'correct';
          }
        }
        feedback.dataset.state = correct ? 'ok' : 'wrong';
        resultBadge.className = 'study-result ' + (correct ? 'study-result-ok' : 'study-result-bad');
        resultBadge.textContent = correct ? '✓ Đúng' : '✗ Sai';
        resultBadge.hidden = false;
        // Keep status short; answer + nghĩa + tip live in the reveal panel.
        if (isStar) {
          const answerLead = correct ? 'Chính xác. Phương án tại ★: ' : 'Chưa đúng. Phương án tại ★: ';
          feedback.textContent = answerLead + answers.map(option => option.key + '. ' + option.text_jp).join(' / ') + '.';
        } else {
          feedback.textContent = correct ? 'Chính xác.' : 'Chưa đúng.';
        }
        const summary = createAnswerSummary(item);
        if (summary) {
          answerSummary.replaceChildren(summary);
          answerSummary.hidden = false;
        } else {
          answerSummary.replaceChildren();
          answerSummary.hidden = true;
        }
        showExplanation(String(choice.key));
        if (!restoring) onSelect(item, String(choice.key));
      });
      options.append(button);
    }
    // Restore only after all options exist so the answer can be highlighted too.
    const selectedButton = [...options.children].find(button => button.dataset.key === selections.get(item.id));
    if (selectedButton) { restoring = true; selectedButton.click(); restoring = false; }
    card.append(options, feedback, answerSummary, detailToggle, detail);
    if (item.stem_gloss_vi) {
      const hint = el('details', '', 'grammar-details study-meaning-hint');
      hint.append(el('summary', 'Gợi ý nghĩa tiếng Việt'), el('p', item.stem_gloss_vi));
      card.append(hint);
    }
  }
  if (item.needs_verify && item.type !== 'practice' && !card.querySelector('.study-badge')) card.append(el('span', 'Cần đối chiếu', 'study-badge'));
  return addKnownToggle(card, item, knownState);
}
