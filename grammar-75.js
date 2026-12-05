/** Ngày 4b — đối chiếu danh sách 75 cấu trúc ôn tủ với Ngày 4 (Top 50). Chỉ đọc; không ghi tiến độ. */
import { h, inline } from './mock-render.js?v=84';
import { formatExamSources } from './exam-prep-list-stats.js?v=84';

const V = new URL(import.meta.url).searchParams.get('v');
const dataUrl = name => `./study-data/${name}${V ? `?v=${V}` : ''}`;
const app = document.getElementById('app');
const statusEl = document.getElementById('mock-status');
const RUBY_KEY = 'jlpt-g75-ruby-v1';
const read = k => { try { return localStorage.getItem(k); } catch { return null; } };
let ruby = read(RUBY_KEY) !== '0';
let filter = 'all';
let doc;
let day4 = new Map();

function evidence(ev) {
  if (!ev) return null;
  const label = ev.pattern_label ? ` (mục thống kê "${ev.pattern_label}")` : '';
  return `32 kỳ: là đáp án ở ${ev.n_exams_answer} kỳ; là đáp án hoặc phương án nhiễu ở ${ev.n_exams_answer_or_distractor} kỳ${label}.`;
}

/** Native append() turns null into the text "null"; drop empty children. */
const put = (el, ...kids) => el.append(...kids.filter(Boolean));
const toSegs = segs => (segs || []).map(s => ({ t: s.text, ...(s.reading ? { r: s.reading } : {}) }));

function card(it) {
  const covered = it.status === 'covered';
  const el = h('article', { class: 'g75-item', 'data-st': it.status },
    h('div', { class: 'g75-head' },
      h('span', { class: 'g75-no' }, `${it.no}.`),
      h('span', { class: 'g75-pat', lang: 'ja' }, inline(it.pattern, it.pattern_ruby, ruby)),
      h('span', { class: 'g75-tag' }, covered ? 'Đã có ở Ngày 4' : 'Bổ sung')));
  if (covered) {
    const d = day4.get(it.day4_id);
    if (!d) return el;
    put(el,
      h('p', { class: 'g75-mean' }, d.meaning),
      d.structure ? h('p', { class: 'g75-struc', lang: 'ja' }, `Cấu trúc: ${d.structure}`) : null,
      d.usage ? h('p', { class: 'g75-note' }, d.usage) : null,
      h('p', { class: 'g75-ex', lang: 'ja' }, inline(d.example_jp, toSegs(d.example_ruby), ruby)),
      h('p', { class: 'g75-vi' }, d.example_vi),
      d.distinction_vi ? h('p', { class: 'g75-note' }, d.distinction_vi) : null,
      formatExamSources(d.exam_stats?.tested_exams) ? h('p', { class: 'g75-evi' }, 'Được hỏi trực tiếp ở: ' + formatExamSources(d.exam_stats.tested_exams)) : null);
  } else {
    const evi = evidence(it.evidence);
    put(el,
      h('p', { class: 'g75-mean' }, it.meaning_vi),
      h('p', { class: 'g75-ex', lang: 'ja' }, inline(it.example_jp, it.example_ruby, ruby)),
      h('p', { class: 'g75-vi' }, it.example_vi),
      h('p', { class: 'g75-note' }, it.note_vi),
      evi ? h('p', { class: 'g75-evi' }, evi) : null);
  }
  return el;
}

function render() {
  app.replaceChildren();
  const items = doc.items.filter(i => filter === 'all' || i.status === filter);
  statusEl.textContent = `${items.length}/${doc.item_count}`;
  const chip = (key, label) => h('button', { type: 'button', class: 'chip', 'aria-pressed': filter === key ? 'true' : 'false', onclick: () => { filter = key; render(); } }, label);
  app.append(
    h('section', { class: 'mock-card' },
      h('h2', {}, 'Đối chiếu 75 cấu trúc với Ngày 4'),
      h('p', { class: 'mock-note' }, `${doc.covered_count} cấu trúc đã có trong Ngày 4 (Top 50 theo thống kê 32 kỳ) và ${doc.extra_count} cấu trúc bổ sung. Ví dụ ở mục bổ sung do tự biên soạn, chưa có người bản ngữ duyệt. Cấu trúc đã có hiển thị luôn nội dung từ Ngày 4; Ngày 4 vẫn là danh sách chính, mục bổ sung chỉ để tham khảo.`),
      h('div', { class: 'chips' }, chip('all', `Tất cả ${doc.item_count}`), chip('covered', `Đã có ở Ngày 4 ${doc.covered_count}`), chip('extra', `Bổ sung ${doc.extra_count}`),
        h('button', { type: 'button', class: 'chip', 'aria-pressed': ruby ? 'true' : 'false', onclick: () => { ruby = !ruby; try { localStorage.setItem(RUBY_KEY, ruby ? '1' : '0'); } catch { /* ignore */ } render(); } }, 'Furigana'))),
    ...items.map(card));
}

(async () => {
  try {
    const [res, res4] = await Promise.all([fetch(dataUrl('grammar-75-crosscheck.json')), fetch(dataUrl('grammar-day-4.json'))]);
    if (!res.ok || !res4.ok) throw new Error('fetch');
    doc = await res.json();
    day4 = new Map((await res4.json()).items.map(i => [i.id, i]));
  } catch {
    app.append(h('p', { class: 'mock-note' }, 'Không tải được dữ liệu. Kiểm tra kết nối rồi tải lại trang.'));
    return;
  }
  render();
})();
