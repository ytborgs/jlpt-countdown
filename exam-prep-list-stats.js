/** Trọng điểm chips + filter from exam-stats-day-1-3.json (exact-match ids only). */

const releaseMatch = import.meta.url.match(/[?&]v=(\d+)/);
const DATA_V = releaseMatch?.[1] || '71';

export async function attachExamPrepStats() {
  let byId = {};
  try {
    const res = await fetch(`./study-data/exam-stats-day-1-3.json?v=${DATA_V}`);
    if (res.ok) {
      const doc = await res.json();
      byId = doc.by_id || {};
    }
  } catch {
  }
  const entries = [...document.querySelectorAll('main .entry[data-item-id]')];
  for (const entry of entries) {
    const meta = byId[entry.dataset.itemId];
    if (!meta) continue;
    entry.dataset.trongDiem = meta.trong_diem ? '1' : '0';
    const lemma = entry.querySelector('.lemma');
    if (!lemma || lemma.querySelector('.tag-tier')) continue;
    if (meta.tier) {
      const tier = document.createElement('span');
      tier.className = 'tag-tier';
      tier.textContent = meta.tier;
      tier.title = meta.rank ? `Hạng ${meta.rank}` : '';
      lemma.append(tier);
    }
    const details = document.createElement('details');
    details.className = 'entry-exam-stats';
    details.innerHTML =
      '<summary>32 kỳ thi (đã khớp)</summary>' +
      `<p>Kỳ xuất hiện: ${meta.exams_appeared ?? 0} · ` +
      `Hỏi trực tiếp: ${meta.exams_tested_direct ?? 0} · ` +
      `PA đúng: ${meta.exams_correct_option ?? 0} · ` +
      `Số kỳ xuất hiện trong phương án sai: ${meta.exams_distractor ?? 0}` +
      (meta.last_exam ? ` · Gần nhất ${meta.last_exam}` : '') +
      '</p>';
    const meaning = entry.querySelector('.meaning');
    if (meaning) meaning.after(details);
  }
  const chips = [...document.querySelectorAll('.filter-bar .filter-chip')];
  let active = 'all';
  const apply = () => {
    for (const entry of entries) {
      if (active === 'trong-diem') {
        entry.hidden = entry.dataset.trongDiem !== '1';
      } else {
        entry.hidden = false;
      }
    }
  };
  for (const chip of chips) {
    chip.addEventListener('click', () => {
      chips.forEach(c => c.classList.toggle('is-active', c === chip));
      active = chip.dataset.filter || 'all';
      apply();
    });
  }
  apply();
}