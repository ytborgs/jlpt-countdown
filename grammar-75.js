/** Ngày 4b — đối chiếu danh sách 75 cấu trúc ôn tủ với Ngày 4 (Top 50). Chỉ đọc; không ghi tiến độ. */
import { h, inline } from './mock-render.js?v=78';

const V = new URL(import.meta.url).searchParams.get('v');
const url = `./study-data/grammar-75-crosscheck.json${V ? `?v=${V}` : ''}`;
const app = document.getElementById('app');
const statusEl = document.getElementById('mock-status');
const RUBY_KEY = 'jlpt-g75-ruby-v1';
const read = k => { try { return localStorage.getItem(k); } catch { return null; } };
let ruby = read(RUBY_KEY) !== '0';
let filter = 'all';
let doc;

function evidence(ev) {
  if (!ev) return 'Không có dòng tương ứng trong bảng thống kê mẫu ngữ pháp của 32 kỳ (chưa có bằng chứng thi).';
  const label = ev.pattern_label ? ` (mục thống kê "${ev.pattern_label}")` : '';
  return `32 kỳ: là đáp án ở ${ev.n_exams_answer} kỳ; là đáp án hoặc phương án nhiễu ở ${ev.n_exams_answer_or_distractor} kỳ${label}.`;
}

function card(it) {
  const covered = it.status === 'covered';
  const el = h('article', { class: 'g75-item', 'data-st': it.status },
    h('div', { class: 'g75-head' },
      h('span', { class: 'g75-no' }, `${it.no}.`),
      h('span', { class: 'g75-pat', lang: 'ja' }, inline(it.pattern, it.pattern_ruby, ruby)),
      h('span', { class: 'g75-tag' }, covered ? 'Đã có ở Ngày 4' : 'Bổ sung')));
  if (covered) {
    el.append(h('a', { class: 'g75-link', href: './study.html#grammar-day-4' }, `Xem trong Ngày 4: ${it.day4_pattern} ›`));
  } else {
    el.append(
      h('p', { class: 'g75-mean' }, it.meaning_vi),
      h('p', { class: 'g75-ex', lang: 'ja' }, inline(it.example_jp, it.example_ruby, ruby)),
      h('p', { class: 'g75-vi' }, it.example_vi),
      h('p', { class: 'g75-note' }, it.note_vi),
      h('p', { class: 'g75-evi' }, evidence(it.evidence)));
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
      h('p', { class: 'mock-note' }, `${doc.covered_count} cấu trúc đã có trong Ngày 4 (Top 50 theo thống kê 32 kỳ) và ${doc.extra_count} cấu trúc bổ sung. Ví dụ ở mục bổ sung do tự biên soạn, chưa có người bản ngữ duyệt. Ngày 4 giữ nguyên là danh sách chính; mục bổ sung chỉ để tham khảo.`),
      h('div', { class: 'chips' }, chip('all', `Tất cả ${doc.item_count}`), chip('covered', `Đã có ở Ngày 4 ${doc.covered_count}`), chip('extra', `Bổ sung ${doc.extra_count}`),
        h('button', { type: 'button', class: 'chip', 'aria-pressed': ruby ? 'true' : 'false', onclick: () => { ruby = !ruby; try { localStorage.setItem(RUBY_KEY, ruby ? '1' : '0'); } catch { /* ignore */ } render(); } }, 'Furigana'))),
    ...items.map(card));
}

(async () => {
  try {
    const res = await fetch(url);
    if (!res.ok) throw new Error(String(res.status));
    doc = await res.json();
  } catch {
    app.append(h('p', { class: 'mock-note' }, 'Không tải được dữ liệu. Kiểm tra kết nối rồi tải lại trang.'));
    return;
  }
  render();
})();
