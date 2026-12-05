/** Compact navigation for the static pre-exam review sheets. No study state is changed. */
(() => {
  const header = document.querySelector('.review-header');
  if (!header || header.classList.contains('review-compact-header')) return;
  const back = header.querySelector('.review-back');
  const titleRow = header.querySelector('.review-title-row');
  const heading = header.querySelector('h1');
  if (!heading) return;

  const top = document.createElement('div');
  top.className = 'review-compact-top';
  if (back) top.append(back);
  top.append(titleRow || heading);

  const tools = document.createElement('div');
  tools.className = 'review-compact-tools';
  const filters = header.querySelector('.filter-bar');
  if (filters) tools.append(filters);

  const nav = header.querySelector('.review-jumps');
  if (nav) {
    const links = [...nav.querySelectorAll('a[href]')];
    if (links.length) {
      const label = document.createElement('label');
      label.className = 'review-jump-label';
      const text = document.createElement('span');
      text.textContent = 'Đi tới';
      const select = document.createElement('select');
      select.setAttribute('aria-label', nav.getAttribute('aria-label') || 'Chuyển tới nhóm bài');
      const placeholder = new Option('Chọn nhóm bài…', '');
      select.append(placeholder);
      for (const link of links) select.append(new Option(link.textContent.trim(), link.getAttribute('href')));
      select.addEventListener('change', () => {
        if (select.value) window.location.assign(select.value);
        select.value = '';
      });
      label.append(text, select);
      nav.replaceChildren(label);
    }
    tools.append(nav);
  }

  const info = document.createElement('details');
  info.className = 'review-header-info';
  const summary = document.createElement('summary');
  summary.textContent = 'Thông tin';
  const content = document.createElement('div');
  content.className = 'review-header-info-content';
  info.append(summary, content);
  for (const child of [...header.children]) {
    if (child.matches('p:not(.review-known-count):not(.exam-filter-status)')) content.append(child);
  }
  tools.append(info);

  const meta = document.createElement('div');
  meta.className = 'review-compact-meta';
  header.prepend(top, tools, meta);
  header.classList.add('review-compact-header');
  document.body.classList.add('exam-compact-review');

  // Counters/help can be inserted later by the existing async statistics module.
  const collectMeta = () => {
    for (const node of header.querySelectorAll('.review-known-count, .exam-filter-status')) {
      if (node.parentElement !== meta) meta.append(node);
    }
    for (const node of header.querySelectorAll('.exam-filter-help')) {
      if (node.parentElement !== content) content.append(node);
    }
    meta.hidden = !meta.children.length;
    info.hidden = !content.children.length;
    document.documentElement.style.setProperty('--review-header-height', header.offsetHeight + 'px');
  };
  const observer = new MutationObserver(() => {
    observer.disconnect();
    collectMeta();
    observer.observe(header, { childList: true, subtree: true });
  });
  collectMeta();
  observer.observe(header, { childList: true, subtree: true });
  if ('ResizeObserver' in window) new ResizeObserver(() => {
    document.documentElement.style.setProperty('--review-header-height', header.offsetHeight + 'px');
  }).observe(header);
  document.addEventListener('click', event => {
    if (!info.contains(event.target)) info.open = false;
  });
  header.addEventListener('keydown', event => {
    if (event.key === 'Escape' && info.open) {
      info.open = false;
      summary.focus();
    }
  });
})();

/** Adds "N3: T7/2018, T12/2020" to questions verified against the 32 real exams (data: study-data/exam-sources.json). */
(() => {
  const page = location.pathname.split('/').pop();
  const spec = {
    'exam-kanji-day-1.html': 'main section.question', 'exam-vocab-day-2-quiz.html': 'main section.question',
    'exam-synonym-day-3-quiz.html': 'main article[id^="s"]', 'exam-usage-day-3.html': 'main article[id^="u"]'
  }[page];
  if (!spec) return;
  const version = (document.currentScript?.src.match(/[?&]v=(\d+)/) || [])[1] || '';
  const format = exams => {
    const parts = [...(exams || [])].sort().reverse().map(e => { const m = /^(\d{4})-T(07|12)$/.exec(e); return m ? 'T' + Number(m[2]) + '/' + m[1] : ''; }).filter(Boolean);
    return parts.length ? 'N3: ' + parts.join(', ') : '';
  };
  fetch('./study-data/exam-sources.json' + (version ? '?v=' + version : '')).then(r => r.ok ? r.json() : Promise.reject()).then(doc => {
    const byNo = (doc.pages || {})[page] || {};
    for (const el of document.querySelectorAll(spec)) {
      const text = format(byNo[(el.id.match(/(\d+)$/) || [])[1]]);
      if (!text) continue;
      const tag = document.createElement('small');
      tag.className = 'exam-source';
      tag.textContent = text;
      (el.querySelector(':scope > .body') || el).prepend(tag);
    }
  }).catch(() => {});
})();
