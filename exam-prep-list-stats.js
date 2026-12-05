/** Shared pre-exam list filters and historical statistics. */
const releaseMatch = import.meta.url.match(/[?&]v=(\d+)/);
const DATA_V = releaseMatch?.[1] || '76';

export const matchesExamFilter = (mode, priority, known) =>
  mode === 'trong-diem' ? priority : mode === 'unknown' ? !known :
  mode === 'known' ? known : true;

const node = (tag, text, cls) => {
  const n = document.createElement(tag);
  if (text) n.textContent = text;
  if (cls) n.className = cls;
  return n;
};
/** ["2018-T07","2020-T12"] -> "N3: T7/2018, T12/2020"; '' when empty. */
export function formatExamSources(exams) {
  const parts = (Array.isArray(exams) ? exams : []).map(e => {
    const m = /^(\d{4})-T(07|12)$/.exec(String(e));
    return m ? 'T' + Number(m[2]) + '/' + m[1] : '';
  }).filter(Boolean);
  return parts.length ? 'N3: ' + parts.join(', ') : '';
}
export function examListStatsText(meta) {
  const lines = [];
  const count = (key, label) => {
    if (Number.isInteger(meta[key]) && meta[key] >= 0) lines.push(label + ': ' + meta[key] + '/32 kỳ');
  };
  count('exams_appeared', 'Số kỳ có từ xuất hiện');
  count('exams_tested_direct', 'Số kỳ được hỏi trực tiếp');
  count('exams_correct_option', 'Số kỳ có từ trong đáp án đúng');
  count('exams_distractor', 'Số kỳ có từ trong phương án sai');
  if (Number.isInteger(meta.rank)) lines.push('Thứ hạng ưu tiên ôn tập: ' + meta.rank);
  const last = String(meta.last_exam || '').match(/^(\d{4})-T(07|12)$/);
  if (last) lines.push('Kỳ gần nhất theo xếp hạng: tháng ' + Number(last[2]) + '/' + last[1]);
  const headline = Number.isInteger(meta.exams_tested_direct) && meta.exams_tested_direct > 0
    ? 'Được hỏi trực tiếp trong ' + meta.exams_tested_direct + ' kỳ'
    : Number.isInteger(meta.exams_appeared) ? 'Xuất hiện trong ' + meta.exams_appeared + ' kỳ' : 'Thống kê các kỳ thi';
  return { summary: (meta.trong_diem ? 'Trọng điểm · ' : '') + headline, lines };
}

export async function attachExamPrepStats() {
  const entries = [...document.querySelectorAll('main .entry[data-item-id]')];
  const bar = document.querySelector('.filter-bar');
  if (!bar) return;
  const priorityButton = bar.querySelector('[data-filter="trong-diem"]');
  if (priorityButton) priorityButton.disabled = true;
  const status = node('p', '', 'exam-filter-status');
  status.setAttribute('aria-live', 'polite');
  bar.after(status);
  const nav = document.querySelector('.review-jumps');
  const help = node('details', '', 'exam-filter-help');
  help.append(node('summary', 'Cách xác định trọng điểm'), node('p', 'Trọng điểm: hạng 1–300 theo dữ liệu phân tích 32 kỳ. S: hạng 1–100; A: 101–300. Các vai trò xuất hiện có thể chồng lặp; thống kê không bảo đảm trúng đề.'));
  status.after(help);
  for (const [mode,label] of [['unknown','Chưa thuộc'],['known','Đã thuộc']]) {
    if (!bar.querySelector('[data-filter="'+mode+'"]')) {
      const b = node('button', label, 'filter-chip');
      b.type = 'button'; b.dataset.filter = mode; bar.append(b);
    }
  }
  const chips = [...bar.querySelectorAll('.filter-chip')];
  let active = 'all', loaded = false, failed = false;
  const known = e => e.querySelector('.review-known-toggle input')?.checked === true;
  const priority = e => e.dataset.trongDiem === '1';
  const apply = () => {
    let visible = 0;
    for (const e of entries) {
      const show = matchesExamFilter(active, priority(e), known(e));
      e.hidden = !show;
      if (show) visible++;
    }
    for (const chip of chips) {
      const selected = chip.dataset.filter === active;
      chip.classList.toggle('is-active', selected);
      chip.setAttribute('aria-pressed', String(selected));
    }
    if (nav) nav.hidden = active !== 'all';
    status.textContent = 'Hiển thị ' + visible + '/' + entries.length + ' mục' +
      (visible === 0 ? ' · Không có mục phù hợp' : '') +
      (failed ? ' · Không tải được thống kê trọng điểm; hãy tải lại trang.' : !loaded ? ' · Đang tải thống kê…' : '');
  };
  for (const chip of chips) chip.addEventListener('click', () => {
    active = chip.dataset.filter || 'all';
    apply();
    const first = entries.find(e => !e.hidden);
    if (first && first.getBoundingClientRect().top < 0) first.scrollIntoView({block:'start'});
  });
  document.addEventListener('change', e => {
    if (e.target.matches('.review-known-toggle input')) apply();
  });
  window.addEventListener('pageshow', apply);
  window.addEventListener('storage', apply);
  apply();
  try {
    const res = await fetch('./study-data/exam-stats-day-1-3.json?v=' + DATA_V);
    if (!res.ok) throw Error('stats unavailable');
    const doc = await res.json();
    let sources = {};
    try {
      const sres = await fetch('./study-data/exam-sources.json?v=' + DATA_V);
      if (sres.ok) sources = (await sres.json()).lists || {};
    } catch { sources = {}; }
    if (!doc.by_id || typeof doc.by_id !== 'object' || !Object.keys(doc.by_id).length) throw Error('stats empty');
    for (const entry of entries) {
      const meta = doc.by_id[entry.dataset.itemId];
      const meaning = entry.querySelector('.meaning');
      if (!meaning) continue;
      const details = node('details', '', 'entry-exam-stats');
      const isPriority = !!meta && meta.trong_diem === true;
      entry.dataset.trongDiem = isPriority ? '1' : '0';
      if (meta) {
        const info = examListStatsText(meta);
        details.append(node('summary', info.summary));
        const list = node('ul', '', 'entry-exam-stats-list');
        for (const line of info.lines) list.append(node('li', line));
        details.append(list);

      }
      const tested = formatExamSources(sources[entry.dataset.itemId]);
      if (tested) {
        if (!details.childNodes.length) details.append(node('summary', 'Thống kê các kỳ thi'));
        let list = details.querySelector('ul');
        if (!list) { list = node('ul', '', 'entry-exam-stats-list'); details.append(list); }
        list.prepend(node('li', 'Được hỏi trực tiếp ở: ' + tested));
      }
      if (details.childNodes.length) meaning.after(details);
    }
    loaded = true;
    if (priorityButton) {
      priorityButton.disabled = false;
      priorityButton.textContent = 'Trọng điểm (' + entries.filter(priority).length + ')';
    }
  } catch {
    failed = true;
  }
  apply();
}
