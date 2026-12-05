/** Shared helpers: display real-exam sources newest-first and order items by them (no data is rewritten). */
const EXAM_ID = /^(\d{4})-T(07|12)$/;

/** Valid exam ids, newest first: ["2010-T07","2021-T07"] -> ["2021-T07","2010-T07"]. */
export const examsNewestFirst = exams =>
  (Array.isArray(exams) ? exams : []).map(String).filter(e => EXAM_ID.test(e)).sort().reverse();

/** ["2018-T07","2020-T12"] -> "N3: T12/2020, T7/2018"; '' when empty. */
export function formatExamSources(exams) {
  const parts = examsNewestFirst(exams).map(e => { const m = EXAM_ID.exec(e); return 'T' + Number(m[2]) + '/' + m[1]; });
  return parts.length ? 'N3: ' + parts.join(', ') : '';
}

/**
 * Display order: items with no verified exam first (original order), then newest exam first.
 * Ties compare the next-newest exam (the longer list first), then the original position.
 * @param {Array<string[]|undefined>} examLists one list per item, in original order
 * @returns {number[]} original indexes in display order
 */
export function orderIndexes(examLists) {
  const keys = examLists.map(examsNewestFirst);
  const cmp = (a, b) => {
    if (!a.length || !b.length) return a.length ? 1 : b.length ? -1 : 0;
    for (let i = 0; i < Math.min(a.length, b.length); i++) if (a[i] !== b[i]) return a[i] > b[i] ? -1 : 1;
    return b.length - a.length;
  };
  return keys.map((_, i) => i).sort((x, y) => cmp(keys[x], keys[y]) || x - y);
}
