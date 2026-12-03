#!/usr/bin/env python3
"""Build Tổng ôn trước giờ thi (HTML + quiz JSON) from committed scripts/data bundle."""
from __future__ import annotations

import html
import json
import re
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BUNDLE = ROOT / "scripts" / "data" / "final-review-bundle.json"
COMPILED = ROOT / "scripts" / "data" / "final-review-compiled.json"


def release_id() -> str:
    m = re.search(r"RELEASE = '(\d+)'", (ROOT / "release.js").read_text(encoding="utf-8"))
    return m.group(1) if m else "68"


def esc(text: str) -> str:
    return html.escape(text or "", quote=True)


def ruby_word(word: str, reading: str = "") -> str:
    if reading and reading != word:
        return f'<ruby lang="ja">{esc(word)}<rt>{esc(reading)}</rt></ruby>'
    return f'<span lang="ja">{esc(word)}</span>'


def vocab_entry(idx: int, row: dict, *, section: str) -> str:
    jp, kana = row.get("jp", ""), row.get("kana", "")
    lemma = ruby_word(jp, kana if kana and kana != jp and any("\u4e00" <= c <= "\u9fff" for c in jp) else "")
    hv = esc(row.get("hanviet") or "")
    meaning = esc(row.get("meaning_vi") or "")
    rank = int(row.get("rank") or idx)
    sync = row.get("sync_targets") or []
    sync_json = esc(json.dumps(sync, ensure_ascii=False))
    tags = []
    if row.get("missing_from_day") or row.get("is_new_to_day"):
        tags.append('<span class="tag tag-new">Mới</span>')
    if row.get("in_day13"):
        tags.append('<span class="tag tag-sync">Đã có Ngày 1–3</span>')
    stats = row.get("stats") or {}
    stat_line = (
        f'<details class="entry-stats"><summary>Thống kê kỳ</summary>'
        f'<p>Xuất hiện: {int(stats.get("exams_appeared", 0))} · '
        f"Hỏi trực tiếp: {int(stats.get('exams_tested', 0))} · "
        f"PA nhiễu: {int(stats.get('exams_distractor', 0))}</p></details>"
    )
    meaning_html = f'<span class="hv">{hv}</span><span class="sep"> · </span><span class="vi">{meaning}</span>' if hv else f'<span class="vi">{meaning}</span>'
    return (
        f'<section id="v{rank}" class="entry" data-section="{section}" data-rank="{rank}" '
        f'data-new="{"1" if row.get("missing_from_day") or row.get("is_new_to_day") else "0"}" '
        f'data-sync-targets="{sync_json}">'
        f'<div class="no">{rank}.</div><div class="body">'
        f'<div class="lemma"><span class="lemma-words">{lemma}'
        f'{f"<span class=reading>{esc(kana)}</span>" if kana and kana != jp else ""}</span>'
        f'{"".join(tags)}</div>'
        f'<div class="meaning">{meaning_html}</div>{stat_line}'
        f'<label class="review-known-toggle"><input type="checkbox" aria-label="Đã nhớ {esc(jp)}">'
        f"<span>Đã nhớ</span></label></div></section>"
    )


def reuse_card(row: dict, idx: int) -> str:
    ref = row.get("ref") or ""
    target = esc(row.get("target") or "")
    reused = esc(row.get("reused_from") or "")
    rtype = esc(row.get("reuse_type") or "")
    return (
        f'<article class="reuse-card" id="r{idx}"><h3 lang="ja">{target}</h3>'
        f"<p><strong>{ref}</strong> ← {reused}</p>"
        f'<p class="meta">{rtype}</p></article>'
    )


def build_html(bundle: dict) -> str:
    rel = release_id()
    top100 = bundle.get("top100") or []
    top300 = bundle.get("top300_verified") or []
    reuse = bundle.get("reuse_meta") or []
    g10 = bundle.get("grammar_top10") or []
    conf = bundle.get("grammar_confusable") or []
    traps = bundle.get("kanji_trap_rules") or []
    tech = bundle.get("techniques") or {}
    disclaimer = bundle.get("disclaimer") or ""

    reuse_html = "".join(reuse_card(r, i + 1) for i, r in enumerate(reuse))
    top100_html = "".join(vocab_entry(i + 1, r, section="top100") for i, r in enumerate(top100))
    top300_html = "".join(vocab_entry(r["rank"], r, section="top300") for r in top300)

    grammar_rows = "".join(
        f"<tr><td lang=ja>{esc(g.get('pattern',''))}</td>"
        f"<td>{esc(g.get('meaning_vi') or '')}</td>"
        f"<td>{int(g.get('n_exams_tested_strict') or g.get('n_exams_tested') or 0)}</td>"
        f"<td>{esc((g.get('last_tested') or '').replace('jlpt-n3-',''))}</td></tr>"
        for g in g10
    )
    conf_rows = "".join(
        f"<tr><td>{esc(c.get('tested_pattern') or '')}</td>"
        f"<td>{esc(c.get('distractor_pattern') or '')}</td>"
        f"<td>{esc(c.get('n_exams') or c.get('n') or '')}</td></tr>"
        for c in conf
    )
    trap_html = "".join(f"<li>{esc(t)}</li>" for t in traps)
    tech_html = ""
    for title, key in (("Đọc", "dokkai"), ("Nghe", "choukai"), ("Chung", "chung")):
        lines = tech.get(key) or []
        if lines:
            tech_html += f"<h3>{title}</h3><ul>{''.join(f'<li>{esc(x)}</li>' for x in lines)}</ul>"

    new_count = sum(1 for r in top100 if r.get("missing_from_day") or r.get("is_new_to_day"))

    return f"""<!doctype html>
<html lang="vi">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
  <meta name="theme-color" content="#0b1729">
  <script src="./theme.js?v={rel}"></script>
  <link rel="stylesheet" href="./theme.css?v={rel}">
  <link rel="icon" type="image/svg+xml" href="./icon.svg">
  <title>Tổng ôn trước giờ thi · JLPT N3</title>
  <link rel="stylesheet" href="./exam-final-review.css?v={rel}">
  <script type="module" src="./exam-final-review.js?v={rel}"></script>
  <script src="./register-sw.js" defer></script>
</head>
<body>
  <header class="review-header">
    <a class="review-back" href="./study.html">← Tài liệu ôn tập N3</a>
    <h1>Tổng ôn trước giờ thi</h1>
    <p class="disclaimer">{esc(disclaimer)}</p>
    <p class="review-known-count" aria-live="polite"></p>
    <div class="filter-bar" role="toolbar" aria-label="Bộ lọc">
      <button type="button" class="filter-chip is-active" data-filter="all">Tất cả</button>
      <button type="button" class="filter-chip" data-filter="top100">Top 100</button>
      <button type="button" class="filter-chip" data-filter="top300">Top 300 (đã khớp)</button>
      <button type="button" class="filter-chip" data-filter="new">Mới ({new_count})</button>
      <button type="button" class="filter-chip" data-filter="unknown">Chưa thuộc</button>
      <button type="button" class="filter-chip" data-filter="known">Đã thuộc</button>
    </div>
    <nav class="review-jumps" aria-label="Mục ôn">
      <a href="#sec-reuse">Tái dùng</a>
      <a href="#sec-top100">Top 100</a>
      <a href="#sec-grammar">Ngữ pháp</a>
      <a href="#sec-traps">Bẫy</a>
      <a href="#sec-tech">Kỹ thuật</a>
      <a href="./study.html#final-review-quiz">43 câu luyện</a>
    </nav>
  </header>
  <main>
    <section id="sec-reuse" class="block">
      <h2>Điểm tái dùng (43)</h2>
      <p class="lede">8 nguyên văn · 5 đổi PA · 30 cùng PA, câu mới. <a href="./study.html#final-review-quiz">Luyện 43 câu biên soạn</a>.</p>
      <div class="reuse-grid">{reuse_html}</div>
    </section>
    <section id="sec-top100" class="block">
      <h2>Top 100 từ vựng (hạng S)</h2>
      <div class="entry-list" data-list="top100">{top100_html}</div>
    </section>
  <section id="sec-top300" class="block" hidden>
      <h2>Top 101–300 (chỉ mục đã khớp Ngày 1–3)</h2>
      <div class="entry-list" data-list="top300">{top300_html}</div>
    </section>
    <section id="sec-grammar" class="block">
      <h2>10 mẫu ngữ pháp hạng S</h2>
      <table class="data-table"><thead><tr><th>Mẫu</th><th>Nghĩa</th><th>Kỳ</th><th>Gần nhất</th></tr></thead>
      <tbody>{grammar_rows}</tbody></table>
      <h3>Cặp dễ nhầm</h3>
      <table class="data-table compact"><thead><tr><th>Đúng</th><th>Nhiễu</th><th>Kỳ</th></tr></thead>
      <tbody>{conf_rows}</tbody></table>
    </section>
    <section id="sec-traps" class="block">
      <h2>Luật bẫy 漢字読み / 表記</h2>
      <ul class="trap-list">{trap_html}</ul>
    </section>
    <section id="sec-tech" class="block">
      <h2>Kỹ thuật làm bài (tóm tắt)</h2>
      {tech_html}
    </section>
  </main>
</body>
</html>
"""


def build_js(new_count: int) -> str:
    rel = release_id()
    return f"""import {{ KNOWN_KEY, loadStudyKnown, patchStudyKnown }} from './study-storage.js?v={rel}';

const topicId = 'exam-final-review';
const filterChips = [...document.querySelectorAll('.filter-chip')];
const counter = document.querySelector('.review-known-count');
const secTop300 = document.querySelector('#sec-top300');
let activeFilter = 'all';

function allEntries() {{
  return [...document.querySelectorAll('.entry')];
}}

function parseSync(el) {{
  try {{
    const raw = el.dataset.syncTargets || '[]';
    return JSON.parse(raw);
  }} catch {{
    return [];
  }}
}}

function syncToDay(entry, on) {{
  for (const t of parseSync(entry)) {{
    if (t.topic && t.entry) patchStudyKnown(t.topic, t.entry, on);
  }}
}}

function applyFilter() {{
  const knownMap = loadStudyKnown()[topicId] || {{}};
  for (const entry of allEntries()) {{
    const rank = Number(entry.dataset.rank) || 0;
    const isNew = entry.dataset.new === '1';
    const section = entry.dataset.section || 'top100';
    const known = knownMap[entry.id] === true;
    let show = true;
    if (activeFilter === 'top100') show = section === 'top100';
  else if (activeFilter === 'top300') show = section === 'top300';
    else if (activeFilter === 'new') show = isNew;
    else if (activeFilter === 'known') show = known;
    else if (activeFilter === 'unknown') show = !known;
    else if (activeFilter === 'all') show = section === 'top100';
    entry.hidden = !show;
  }}
  if (secTop300) secTop300.hidden = activeFilter !== 'top300';
}}

function updateCount() {{
  const knownMap = loadStudyKnown()[topicId] || {{}};
  const n = allEntries().filter(e => e.dataset.section === 'top100' && knownMap[e.id]).length;
  counter.textContent = `Đã nhớ Top 100: ${{n}} / 100 · Mới (chưa có Ngày 1–3): {new_count}`;
}}

for (const entry of allEntries()) {{
  const input = entry.querySelector('.review-known-toggle input');
  if (!input) continue;
  input.addEventListener('change', () => {{
    entry.classList.toggle('is-known', input.checked);
    patchStudyKnown(topicId, entry.id, input.checked);
    syncToDay(entry, input.checked);
    updateCount();
    if (activeFilter === 'known' || activeFilter === 'unknown') applyFilter();
  }});
}}

function restore() {{
  const saved = loadStudyKnown()[topicId] || {{}};
  for (const entry of allEntries()) {{
    const on = saved[entry.id] === true;
    const input = entry.querySelector('.review-known-toggle input');
    if (input) input.checked = on;
    entry.classList.toggle('is-known', on);
  }}
  updateCount();
  applyFilter();
}}

for (const chip of filterChips) {{
  chip.addEventListener('click', () => {{
    filterChips.forEach(c => c.classList.toggle('is-active', c === chip));
    activeFilter = chip.dataset.filter || 'all';
    applyFilter();
  }});
}}

restore();
window.addEventListener('pageshow', restore);
window.addEventListener('storage', ev => {{
  if (ev.key === KNOWN_KEY || ev.key === null) restore();
}});
"""


def build_css() -> str:
    return """/* Tổng ôn — mobile first */
* { box-sizing: border-box; }
body {
  font: 15px/1.5 system-ui, sans-serif;
  color: var(--text);
  max-width: 860px;
  margin: 0 auto;
  padding: 0 14px calc(28px + env(safe-area-inset-bottom));
  background: var(--bg);
}
.review-header {
  position: sticky;
  top: 0;
  z-index: 5;
  background: var(--bg);
  border-bottom: 1px solid var(--line);
  padding: calc(8px + env(safe-area-inset-top)) 0 10px;
}
.review-back { color: var(--accent); text-decoration: none; min-height: 44px; display: inline-flex; align-items: center; }
.disclaimer { font-size: 12px; color: var(--muted); margin: 6px 0; }
.filter-bar { display: flex; flex-wrap: wrap; gap: 6px; margin: 8px 0; }
.filter-chip {
  min-height: 36px;
  padding: 4px 12px;
  border-radius: 999px;
  border: 1px solid var(--line);
  background: var(--card);
  color: var(--text);
  font-size: 13px;
  cursor: pointer;
}
.filter-chip.is-active { border-color: var(--accent); color: var(--accent); }
.review-jumps { display: flex; flex-wrap: wrap; gap: 6px; font-size: 13px; }
.review-jumps a { color: var(--accent); }
.block { margin: 24px 0; scroll-margin-top: 120px; }
.block h2 { font-size: 20px; margin: 0 0 8px; }
.lede { font-size: 13px; color: var(--muted); }
.reuse-grid { display: grid; gap: 8px; }
.reuse-card {
  border: 1px solid var(--line);
  border-radius: 12px;
  padding: 10px 12px;
  background: var(--card);
}
.reuse-card h3 { margin: 0 0 4px; font-size: 16px; }
.reuse-card .meta { font-size: 12px; color: var(--muted); margin: 0; }
.entry {
  display: grid;
  grid-template-columns: 36px 1fr;
  gap: 8px;
  padding: 10px 12px;
  margin-bottom: 8px;
  border: 1px solid var(--line);
  border-radius: 12px;
  background: var(--card);
}
.entry.is-known { border-color: var(--green); }
.entry .body { display: grid; grid-template-columns: 1fr auto; gap: 4px 8px; align-items: center; min-width: 0; }
.entry .lemma { grid-column: 1 / -1; display: flex; flex-wrap: wrap; gap: 6px; align-items: baseline; }
.entry .meaning { grid-column: 1; font-size: 14px; }
.entry-stats { grid-column: 1 / -1; font-size: 12px; color: var(--muted); }
.review-known-toggle { grid-column: 2; font-size: 12px; color: var(--muted); display: inline-flex; gap: 6px; align-items: center; min-height: 44px; }
.tag { font-size: 10px; padding: 2px 6px; border-radius: 6px; background: var(--green-bg); color: var(--green); }
.tag-new { background: #3a2a10; color: #f0c060; }
.data-table { width: 100%; border-collapse: collapse; font-size: 13px; }
.data-table th, .data-table td { border: 1px solid var(--line); padding: 6px 8px; text-align: left; }
.data-table.compact { font-size: 12px; }
.trap-list { padding-left: 1.2em; font-size: 14px; }
.hv { font-weight: 650; color: var(--accent); }
.sep { color: var(--muted); }
.reading { color: var(--muted); font-size: 13px; }
.review-known-count { font-size: 13px; color: var(--green); margin: 4px 0; }
@media (min-width: 900px) {
  body { max-width: 1000px; font-size: 16px; }
  .reuse-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
}
"""


def main() -> None:
    if not BUNDLE.is_file() or not COMPILED.is_file():
        raise SystemExit("Run scripts/gen_final_review_data.py locally first (commits scripts/data/*.json).")
    bundle = json.loads(BUNDLE.read_text(encoding="utf-8"))
    compiled = json.loads(COMPILED.read_text(encoding="utf-8"))
    items = compiled["items"]
    rel = release_id()
    new_count = sum(1 for r in bundle.get("top100") or [] if r.get("missing_from_day") or r.get("is_new_to_day"))
    quiz_doc = {
        "schema_version": "1.0",
        "document_id": "final-review-quiz",
        "title": "Tổng ôn — 43 câu tái dùng (biên soạn)",
        "type": "practice",
        "level": "N3",
        "content_source": "compiled_practice",
        "produced_at": datetime.now(timezone.utc).isoformat(),
        "producer": "scripts/build-final-review.py",
        "item_count": len(items),
        "notes": [
            "Câu luyện tập biên soạn; answer_source=ai_compiled.",
            "Nguồn đáp án gốc chỉ tham khảo trong giải thích.",
        ],
        "items": items,
    }
    out_json = ROOT / "study-data" / "final-review-quiz.json"
    out_json.write_text(json.dumps(quiz_doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (ROOT / "exam-final-review.html").write_text(build_html(bundle), encoding="utf-8")
    (ROOT / "exam-final-review.js").write_text(build_js(new_count), encoding="utf-8")
    (ROOT / "exam-final-review.css").write_text(build_css(), encoding="utf-8")
    print(f"wrote final-review-quiz.json ({len(items)}), exam-final-review.* (release {rel})")


if __name__ == "__main__":
    main()