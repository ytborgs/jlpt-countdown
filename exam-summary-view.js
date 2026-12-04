/** Presentation-only toggle. Original entries, IDs and known controls stay in place. */
export const summaryKind = (pathname, hash = '') => {
  const page = pathname.split('/').pop();
  if (page === 'exam-kanji-day-1-list.html' || page === 'exam-vocab-day-2.html') return 'words';
  if (page === 'exam-synonym-day-3.html') return 'synonyms';
  if (page === 'study.html' && hash.split('?')[0] === '#grammar-day-4') return 'grammar';
  return null;
};

export const summaryColumns = kind => kind === 'grammar'
  ? ['STT', 'Mẫu ngữ pháp', 'Ý nghĩa', 'Cấu trúc', 'Đã thuộc']
  : ['STT', kind === 'synonyms' ? 'Cặp đồng nghĩa · Cách đọc' : 'Từ · Cách đọc', 'Hán Việt · Nghĩa', 'Đã nhớ'];

export function startSummaryView() {
  const studyPage = location.pathname.endsWith('/study.html');
  if (!studyPage && !summaryKind(location.pathname, location.hash)) return;
  const root = studyPage ? document.getElementById('study-list') : document.querySelector('main');
  const toolbar = studyPage ? document.querySelector('.study-known-strip') : document.querySelector('.review-compact-tools') || document.querySelector('.review-header');
  if (!root || !toolbar || document.getElementById('exam-summary-toggle')) return;
  const button = document.createElement('button');
  button.type = 'button';
  button.id = 'exam-summary-toggle';
  button.className = 'exam-summary-toggle';
  button.setAttribute('aria-label', 'Chuyển giữa bảng tổng hợp và dạng thẻ');
  let preferred = false;
  const header = document.querySelector(studyPage ? '.library-toolbar' : '.review-header');
  const measureHeader = () => {
    if (header) document.documentElement.style.setProperty('--summary-header-height', header.offsetHeight + 'px');
  };
  if (header && typeof ResizeObserver !== 'undefined') new ResizeObserver(measureHeader).observe(header);
  measureHeader();

  const setClass = (name, on) => {
    if (document.body.classList.contains(name) !== on) document.body.classList.toggle(name, on);
  };
  const refresh = () => {
    const kind = summaryKind(location.pathname, location.hash);
    const available = !!kind && !document.body.classList.contains('study-flash-active');
    const active = preferred && available;
    if (button.hidden === available) button.hidden = !available;
    button.textContent = active ? 'Dạng thẻ' : 'Bảng tổng hợp';
    button.setAttribute('aria-pressed', String(active));
    setClass('exam-summary-view', active);
    setClass('exam-summary-grammar', active && kind === 'grammar');
    let columns = root.querySelector(':scope > .review-summary-columns');
    if (active && !columns) {
      columns = document.createElement('div');
      columns.className = 'review-summary-columns';
      // Visual column guide; source headings and real controls keep their native semantics.
      columns.setAttribute('aria-hidden', 'true');
      for (const label of summaryColumns(kind)) {
        const cell = document.createElement('span');
        cell.textContent = label;
        columns.append(cell);
      }
      root.prepend(columns);
    }
    if (columns) columns.hidden = !active;
  };
  button.addEventListener('click', () => {
    const headerBottom = header?.getBoundingClientRect().bottom || 0;
    const entries = [...root.querySelectorAll(studyPage ? '.grammar-card' : '.entry')];
    const anchor = entries.find(entry => !entry.hidden && entry.getBoundingClientRect().bottom > headerBottom);
    const before = anchor?.getBoundingClientRect().top;
    preferred = !preferred;
    refresh();
    if (anchor && before != null) requestAnimationFrame(() => {
      if (!anchor.isConnected) return;
      const columns = root.querySelector(':scope > .review-summary-columns');
      const minimum = (header?.getBoundingClientRect().bottom || 0) + (columns && !columns.hidden ? columns.offsetHeight : 0) + 4;
      window.scrollBy(0, anchor.getBoundingClientRect().top - Math.max(before, minimum));
    });
  });
  const info = toolbar.querySelector('.review-header-info');
  if (info) toolbar.insertBefore(button, info); else toolbar.append(button);
  new MutationObserver(refresh).observe(root, { childList: true });
  if (studyPage) {
    window.addEventListener('hashchange', refresh);
    new MutationObserver(refresh).observe(document.body, { attributes: true, attributeFilter: ['class'] });
  }
  refresh();
}

if (typeof document !== 'undefined') {
  if (document.readyState === 'complete') startSummaryView();
  else document.addEventListener('DOMContentLoaded', startSummaryView, { once: true });
}
