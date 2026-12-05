/**
 * "STT Order" for the static review pages: entries with no verified exam first, then newest exam first.
 * The original number is kept in data-source-no (hidden); ids, data files and other pages are untouched.
 */
import { orderIndexes } from './exam-order-core.js?v=83';

const page = location.pathname.split('/').pop();
const version = (import.meta.url.match(/[?&]v=(\d+)/) || [])[1] || '';
const LIST = { items: 'main .entry[data-item-id]', no: '.no', exams: (el, doc) => doc.lists?.[el.dataset.itemId], chunk: 30 };
const QUIZ = (items, no) => ({ items, no, exams: (el, doc) => doc.pages?.[page]?.[(el.id.match(/(\d+)$/) || [])[1]], chunk: 25 });
const SPEC = {
  'exam-kanji-day-1-list.html': LIST, 'exam-vocab-day-2.html': LIST, 'exam-synonym-day-3.html': LIST,
  'exam-kanji-day-1.html': QUIZ('main section.question', '.no'), 'exam-vocab-day-2-quiz.html': QUIZ('main section.question', '.no'),
  'exam-usage-day-3.html': QUIZ('main article[id^="u"]', '.qno'),
  'exam-synonym-day-3-quiz.html': { ...QUIZ('main article[id^="s"]', '.qno'), grouped: true }
}[page];

function renumber(els, spec) {
  els.forEach((el, i) => {
    const no = el.querySelector(spec.no);
    if (!no) return;
    if (!el.dataset.sourceNo) el.dataset.sourceNo = (el.id.match(/(\d+)$/) || [])[1] || '';
    no.textContent = (i + 1) + '.';
    no.title = 'STT Order';
  });
}

function rebuildJumps(els, spec) {
  const nav = document.querySelector('.review-jumps');
  if (!nav) return;
  const groups = [];
  for (let s = 0; s < els.length; s += spec.chunk) {
    groups.push({ href: '#' + els[s].id, text: (s + 1) + '–' + Math.min(s + spec.chunk, els.length) });
  }
  const links = [...nav.querySelectorAll(':scope > a')];
  if (links.length) {
    links.forEach((a, i) => { if (!groups[i]) a.remove(); });
    groups.forEach((g, i) => {
      const a = links[i] || nav.appendChild(Object.assign(document.createElement('a'), { href: g.href }));
      a.setAttribute('href', g.href); a.textContent = g.text;
    });
  }
  const select = nav.querySelector('select');
  if (select) {
    select.replaceChildren(new Option('Chọn nhóm bài…', ''), ...groups.map(g => new Option(g.text, g.href)));
  }
}

async function run() {
  if (!SPEC) return;
  const els = [...document.querySelectorAll(SPEC.items)];
  if (!els.length) return;
  let doc;
  try {
    const res = await fetch('./study-data/exam-sources.json' + (version ? '?v=' + version : ''));
    if (!res.ok) return;
    doc = await res.json();
  } catch { return; }
  const exams = els.map(el => SPEC.exams(el, doc));
  const order = orderIndexes(exams).map(i => els[i]);
  if (SPEC.grouped) {
    // Month headings already group this page newest-first; only the unverified items move to the top.
    const main = els[0].parentElement;
    const firstHeading = main.querySelector('h3.period');
    const unknown = order.filter((el, i) => !exams[els.indexOf(el)]?.length);
    if (firstHeading) for (const el of unknown) firstHeading.before(el);
    const final = [...document.querySelectorAll(SPEC.items)];
    renumber(final, SPEC); rebuildJumps(final, SPEC);
  } else {
    const parent = els[0].parentElement;
    for (const el of order) parent.append(el);
    renumber(order, SPEC); rebuildJumps(order, SPEC);
  }
  if (location.hash.length > 1) document.getElementById(decodeURIComponent(location.hash.slice(1)))?.scrollIntoView();
}
run();
