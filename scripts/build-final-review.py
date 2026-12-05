#!/usr/bin/env python3
"""Build Tổng ôn trước giờ thi (HTML + quiz JSON) from committed scripts/data bundle."""
from __future__ import annotations

import html
from html.parser import HTMLParser
import json
import re
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BUNDLE = ROOT / "scripts" / "data" / "final-review-bundle.json"
COMPILED = ROOT / "scripts" / "data" / "final-review-compiled.json"
CURATION = ROOT / "scripts" / "data" / "final-review-curation.json"
RUBY = re.compile(r"\{([^{}|]+)\|([^{}|]+)\}")
KANJI = re.compile(r"[\u4e00-\u9fff々]")
KANJI_SUBTYPES = {"kanji_reading_mcq", "kanji_writing_mcq"}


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
    plain = f'<span class="lemma-plain" lang="ja" aria-hidden="true">{esc(jp)}</span>' if lemma.startswith("<ruby") else ""
    hv = esc(row.get("hanviet") or "")
    meaning = esc(row.get("meaning_vi") or "")
    rank = int(row.get("rank") or idx)
    sync = row.get("sync_targets") or []
    sync_json = esc(json.dumps(sync, ensure_ascii=False))
    tags = []
    missing = bool(row.get("missing_from_day"))
    unsynced = not sync
    if missing:
        tags.append('<span class="tag tag-new">Thiếu ở Ngày 1–3</span>')
    elif unsynced:
        tags.append('<span class="tag tag-unsynced">Chưa đồng bộ</span>')
    else:
        tags.append('<span class="tag tag-sync">Đồng bộ Ngày 1–3</span>')
    stats = row.get("stats") or {}
    stat_line = (
        f'<details class="entry-stats"><summary>Thống kê các kỳ thi</summary>'
        f'<p>Xuất hiện: {int(stats.get("exams_appeared", 0))} · '
        f"Hỏi trực tiếp: {int(stats.get('exams_tested', 0))} · "
        f"Số kỳ xuất hiện trong phương án sai: {int(stats.get('exams_distractor', 0))}</p></details>"
    ) if stats else ""
    meaning_html = f'<span class="hv">{hv}</span><span class="sep"> · </span><span class="vi">{meaning}</span>' if hv else f'<span class="vi">{meaning}</span>'
    return (
        f'<section id="v{rank}" class="entry" data-section="{section}" data-rank="{rank}" '
        f'data-missing="{"1" if missing else "0"}" data-unsynced="{"1" if unsynced else "0"}" '
        f'data-sync-targets="{sync_json}">'
        f'<div class="no">{rank}.</div><div class="body">'
        f'<div class="lemma"><span class="lemma-words">{lemma}'
        f'{plain}</span>'
        f'{"".join(tags)}</div>'
        f'<div class="meaning">{meaning_html}</div>{stat_line}'
        f'<label class="review-known-toggle"><input type="checkbox" aria-label="Đã nhớ {esc(jp)}">'
        f"<span>Đã nhớ</span></label></div></section>"
    )


def reuse_card(row: dict, idx: int, question: dict) -> str:
    labels = {"A": "Câu hỏi từng xuất hiện giống nguyên văn",
              "B": "Cùng câu hỏi, thay đổi phương án lựa chọn",
              "C": "Cùng từ và bộ phương án, đổi câu ví dụ"}
    label = labels[str(row["reuse_type"])[0]]
    correct = next(c for c in question["choices"] if c["key"] == question["correct_answer"])
    analysis = next(a for a in question["choice_analyses"] if a["key"] == question["correct_answer"])
    example = question.get("completed_jp") or question["stem_jp"].replace("（　）", correct["text_jp"]).replace("＿", "")
    return (
        f'<article class="reuse-card" id="r{idx}"><h3 lang="ja">{esc(row["target"])}</h3>'
        f'<details><summary>Xem ví dụ và giải thích</summary>'
        f'<p lang="ja" class="review-example">{esc(example)}</p>'
        f'<p>{esc(question.get("stem_gloss_vi"))}</p>'
        f'<p><strong>Đáp án:</strong> <span lang="ja">{esc(correct["text_jp"])}</span> — {esc(analysis["reason_vi"])}</p>'
        f'<p class="meta">{esc(label)} · Tham chiếu: {esc(row["ref"])} và {esc(row["reused_from"])}</p>'
        f'</details></article>'
    )


def render_condensed_grammar() -> str:
    """Build source-only N3 summary; position statistics never identify exact patterns."""
    doc = json.loads((ROOT / "scripts/data/final-review-condensed-grammar.json").read_text(encoding="utf-8"))
    positions = []
    for index in range(13):
        counts = sorted(((g["group"], g["counts"][index]) for g in doc["position_map"]["groups"]), key=lambda pair: -pair[1])
        positive = [(name, count) for name, count in counts if count]
        entries = []
        for name, count in positive:
            value = esc(f"{name}: {count}/22")
            entries.append(f"<strong>{value}</strong>" if count == positive[0][1] else value)
        positions.append(f'<tr><th scope="row">Câu {index + 1}</th><td>{" · ".join(entries)}</td></tr>')
    groups = []
    jumps = []
    for group in doc["groups"]:
        gid = esc(group["id"])
        title = esc(f'{group["number"]}. {group["title"]}')
        jumps.append(f'<a href="#{gid}">{title}</a>')
        rows = []
        for index, row in enumerate(group["rows"], 1):
            rows.append(f'<tr class="ctnp-family"><th colspan="2" scope="rowgroup">{index}. {esc(row["pattern"])} <small>· {row["occurrences"]} lượt trong tài liệu</small></th></tr>')
            for variant in row["variants"]:
                rows.append(f'<tr class="ctnp-variant"><td data-label="Mẫu" lang="ja">{esc(variant["pattern"])}</td><td data-label="Nghĩa mẫu">{esc(variant["meaning_vi"])}</td></tr>')
        groups.append(f'<details class="ctnp-group" id="{gid}"><summary>{title} <small>({len(group["rows"])} cụm mẫu)</small></summary><p class="meta">{esc(group["question_hint"])} · Trang {group["source_page"]} bản đính kèm.</p><table class="ctnp-table"><caption>{esc(group["title"])} — mẫu và nghĩa</caption><thead><tr><th scope="col">Mẫu</th><th scope="col">Nghĩa</th></tr></thead><tbody>{"".join(rows)}</tbody></table></details>')
    total = sum(len(g["rows"]) for g in doc["groups"])
    return f'''<details id="grammar-condensed-n3" class="ctnp-summary">
      <summary>Bảng tổng hợp CTNP N3 · {total} cụm mẫu / 12 nhóm</summary>
      <p>Tra theo thứ tự câu 1–13, rồi mở nhóm để ôn các mẫu và nghĩa trong tài liệu cô đọng.</p>
      <p class="meta">Nguồn: Bản cô đọng — Thống kê &amp; luyện thi CTNP trọng điểm JLPT N3 &amp; N2, phần N3, trang 5–17 bản đính kèm. Số lượt là thống kê của tài liệu trên 22 đề, chưa đối chiếu độc lập; không phải xác suất hoặc thứ tự cố định của đề thi sắp tới.</p>
      <details class="ctnp-position" open><summary>Tra theo câu 1–13 · 問題1</summary>
      <p>Nhóm có nhiều lượt nhất ở mỗi vị trí được in đậm. Bảng chỉ xác định nhóm, không xác định chính xác mẫu ngữ pháp cho từng câu.</p>
      <table class="ctnp-table ctnp-position-table"><caption>Vị trí câu hỏi theo thống kê trong tài liệu (trang 5)</caption><thead><tr><th scope="col">Câu</th><th scope="col">Nhóm — số lượt / 22 đề</th></tr></thead><tbody>{"".join(positions)}</tbody></table></details>
      <nav class="ctnp-jumps" aria-label="12 nhóm ngữ pháp trong tài liệu">{"".join(jumps)}</nav>
      <p class="meta">Các bảng dưới giữ thứ tự 12 nhóm và thứ tự cụm mẫu của nguồn. Một cụm có thể gồm nhiều dạng; số lượt tính cho cả cụm, không cộng lại theo từng dạng.</p>
      {"".join(groups)}
    </details>'''


def render_review_tips() -> dict[str, str]:
    """Render curated notes without changing the graded practice data or progress IDs."""
    document = json.loads((ROOT / "scripts/data/final-review-tips.json").read_text(encoding="utf-8"))
    rendered = {}
    for group in document["groups"]:
        cards = []
        for card in group["cards"]:
            parts = []
            if card.get("steps"):
                parts.append("<ol>" + "".join(f"<li>{esc(s)}</li>" for s in card["steps"]) + "</ol>")
            if card.get("signals"):
                parts.append('<dl class="lesson-signals">' + "".join(
                    f'<dt lang="ja">{esc(jp)}</dt><dd>{esc(vi)}</dd>' for jp, vi in card["signals"]
                ) + "</dl>")
            example = card.get("example")
            if example:
                parts.append(f'<p class="lesson-jp" lang="ja">{esc(example["jp"])}</p><p>{esc(example["vi"])}</p>')
                parts.append(f'<p><strong>Cách suy luận:</strong> {esc(example["explanation"])}</p>')
            star = card.get("star")
            if star:
                choices = "".join(f'<li lang="ja">{esc(c["key"])}. {esc(c["text_jp"])}</li>' for c in star["choices"])
                parts.append(f'<p class="lesson-jp" lang="ja">{esc(star["stem_jp"])}</p><ul class="review-tip-choices">{choices}</ul>')
                parts.append('<details class="review-tip-solution"><summary>Xem thứ tự và đáp án ★</summary>'
                             + f'<p><strong>Thứ tự:</strong> {esc(" → ".join(star["correct_order"]))}</p>'
                             + f'<p class="lesson-jp" lang="ja">{esc(star["completed_jp"])}</p>'
                             + f'<p>{esc(star["completed_vi"])}</p><p>{esc(star["explanation"])}</p></details>')
            if card.get("note"):
                parts.append(f'<p class="review-tip-note"><strong>Lưu ý:</strong> {esc(card["note"])}</p>')
            cards.append(
                f'<details class="lesson-card review-tip-card" id="{esc(card["id"])}">'
                + f'<summary><strong>{esc(card["title"])}</strong><span class="review-tip-summary">{esc(card["summary"])}</span></summary>'
                + '<div class="review-tip-content">' + "".join(parts) + '</div></details>'
            )
        if group["id"] == "star":
            rendered[group["id"]] = ('<section id="sec-star-tips" class="block review-tip-group">'
                + f'<h2>{esc(group["title"])}</h2><p class="lede">Mở từng thẻ để xem cách làm và ví dụ tự luyện.</p>'
                + '<div class="lesson-grid">' + "".join(cards) + '</div></section>')
        else:
            rendered[group["id"]] = (f'<div id="tips-{esc(group["id"])}" class="review-tip-group">'
                + f'<h3>{esc(group["title"])}</h3><div class="lesson-grid">' + "".join(cards) + '</div></div>')
    return rendered


CONDENSED_GRAMMAR_CSS = """
/* Source grammar summary: semantic desktop tables, stacked rows on mobile. */
.ctnp-summary { margin:20px 0; padding:12px 16px; border:1px solid var(--line); border-radius:12px; min-width:0; }
.ctnp-summary > summary { cursor:pointer; font-weight:700; color:var(--accent); padding:8px 0; }
.ctnp-group, .ctnp-position { margin:14px 0; min-width:0; }
.ctnp-group > summary, .ctnp-position > summary { cursor:pointer; font-weight:600; padding:10px 0; min-height:44px; box-sizing:border-box; }
.ctnp-group summary small { font-weight:400; color:var(--muted); }
.ctnp-summary summary:focus-visible { outline:2px solid var(--accent); outline-offset:3px; }
.ctnp-jumps { display:flex; flex-wrap:wrap; gap:8px; margin:16px 0; }
.ctnp-jumps a { padding:6px 10px; border:1px solid var(--line); border-radius:8px; font-size:14px; }
.ctnp-table { width:100%; table-layout:fixed; border-collapse:collapse; font-size:16px; line-height:1.65; }
.ctnp-table caption { text-align:left; font-weight:600; padding:8px 0; word-break:normal; }
.ctnp-table th, .ctnp-table td { border-bottom:1px solid var(--line); padding:10px 12px; text-align:left; vertical-align:top; overflow-wrap:anywhere; }
.ctnp-table thead { color:var(--muted); }
.ctnp-family th { background:var(--surface,transparent); border-top:1px solid var(--line); }
.ctnp-family small { color:var(--muted); font-weight:400; }
.ctnp-variant td[lang="ja"] { font-size:19px; }
.ctnp-position-table th:first-child { width:64px; }
.exam-compact-review .ctnp-group[id], .exam-compact-review .ctnp-summary[id] { scroll-margin-top:calc(var(--review-header-height,120px) + 12px); }
@media screen and (max-width:600px) {
  .ctnp-summary { padding:10px; }
  .ctnp-table, .ctnp-table caption, .ctnp-table tbody, .ctnp-table tr, .ctnp-table td, .ctnp-table th { display:block; width:100%; box-sizing:border-box; min-width:0; }
  .ctnp-table caption { word-break:normal; overflow-wrap:normal; }
  .ctnp-table thead { display:none; }
  .ctnp-table th, .ctnp-table td { padding:8px; }
  .ctnp-variant { border-bottom:1px solid var(--line); padding:6px 0; }
  .ctnp-variant td { border:0; padding:4px 8px; }
  .ctnp-variant td[data-label="Nghĩa mẫu"]::before { content:"Nghĩa · "; color:var(--muted); font-size:14px; }
  .ctnp-position-table th:first-child { width:100%; border:0; padding-bottom:0; }
  .ctnp-position-table td { padding-top:4px; }
  .ctnp-jumps { display:grid; grid-template-columns:minmax(0,1fr); }
}
"""


TIP_CARD_CSS = """
/* Section headings toggle the entire content while preserving anchor IDs. */
.exam-compact-review main section.block[id], .exam-compact-review .review-tip-card[id] { scroll-margin-top:calc(var(--review-header-height, 120px) + 12px); }
.review-section > .review-section-title { display:flex; align-items:center; gap:12px; cursor:pointer; list-style:none; min-height:48px; border-bottom:1px solid var(--line); padding:8px 0; }
.review-section-title::-webkit-details-marker { display:none; }
.review-section > .review-section-title::after { content:"＋"; margin-left:auto; color:var(--accent); flex:none; }
.review-section[open] > .review-section-title::after { content:"−"; }
.review-section-title h2 { margin:0; font-size:inherit; }
.review-section > .review-section-title { font-size:20px; font-weight:700; }
.review-section-title:focus-visible { outline:2px solid var(--accent); outline-offset:4px; }
.review-section-content { padding-top:12px; }
/* Sticky headings stay within their own section, below the measured page header. */
@media screen {
  .exam-compact-review .review-section[open] > .review-section-title {
    position:sticky; top:var(--review-header-height, 120px); z-index:20;
    background:var(--bg);
  }
  .exam-compact-review .review-section[open] [id] {
    scroll-margin-top:calc(var(--review-header-height,120px) + var(--review-section-title-height,64px) + 12px);
  }
}

.review-plan-steps { padding-left:1.4em; margin:10px 0; }
.review-plan-steps li { margin:6px 0; }
.review-plan-lead { margin:0; }
@media print {
  .review-section > .review-section-title::after { display:none; }
  .review-section > .review-section-content { display:block !important; }
  .review-section::details-content { content-visibility:visible; }
}

.review-theory-group { margin:18px 0; }
.review-theory-group > h3 { font-size:18px; margin:0 0 8px; }
.review-theory-card { align-self:start; }
.review-theory-card > summary { cursor:pointer; line-height:1.6; }
.review-theory-more { margin:20px 0; padding:12px; border:1px solid var(--line); border-radius:12px; }
.review-theory-more > summary { cursor:pointer; color:var(--accent); font-weight:600; min-height:36px; }
.theory-jumps { display:flex; flex-wrap:wrap; gap:6px; margin:10px 0; }
.theory-jumps a { border:1px solid var(--line); border-radius:999px; padding:6px 10px; color:var(--accent); font-size:14px; }
.exam-compact-review .review-theory-card[id] { scroll-margin-top:calc(var(--review-header-height,120px) + 12px); }

.review-theory-card.has-phrases[open] { grid-column:1 / -1; }
.review-phrase-tables h4 { margin:18px 0 8px; font-size:17px; }
.review-phrase-table { width:100%; border-collapse:collapse; table-layout:fixed; margin:16px 0; font-size:15px; }
.review-phrase-table caption { text-align:left; font-weight:700; color:var(--accent); margin-bottom:8px; }
.review-phrase-table th, .review-phrase-table td { padding:10px; border:1px solid var(--line); text-align:left; vertical-align:top; overflow-wrap:anywhere; }
.review-phrase-table th { background:var(--bg); font-weight:600; }
.review-phrase-table td[lang="ja"] { font-size:18px; line-height:1.8; }
.review-phrase-table th:first-child { width:34%; }
.review-phrase-table th:nth-child(2) { width:24%; }
@media screen and (max-width:600px) {
  .review-phrase-table, .review-phrase-table tbody { display:block; }
  /* A block table needs a block caption too; table-caption otherwise creates a narrow anonymous table. */
  .review-phrase-table caption { display:block; width:100%; min-width:0; max-width:100%; white-space:normal; word-break:normal; overflow-wrap:normal; line-height:1.5; }
  .review-phrase-table thead { position:absolute; width:1px; height:1px; clip-path:inset(50%); overflow:hidden; }
  .review-phrase-table tr { display:block; border:1px solid var(--line); border-radius:10px; margin:8px 0; padding:8px 10px; }
  .review-phrase-table td { display:block; border:0; padding:4px 0; font-size:16px; }
  .review-phrase-table td::before { content:attr(data-label) " · "; color:var(--muted); font-size:13px; font-weight:600; }
  .review-phrase-table td[lang="ja"] { font-size:20px; }
}

/* Supplemental study notes: collapsed summaries keep the page easy to scan. */
.review-tip-group { margin-top: 22px; }
.review-tip-group > h3 { margin: 0 0 10px; font-size: 18px; }
.lesson-grid > .review-tip-card { align-self: start; }
.review-tip-card > summary { line-height: 1.6; }
.review-tip-summary { display: block; margin-top: 5px; font-size: 15px; font-weight: 400; color: var(--text); }
.review-tip-content { margin-top: 10px; }
.review-tip-content li { margin: 6px 0; line-height: 1.7; }
.review-tip-content ol { padding-left: 1.3em; }
.review-tip-note { border-left: 2px solid var(--accent); padding-left: 10px; }
.review-tip-choices { list-style: none; padding: 0; display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 6px 12px; }
.review-tip-solution { margin-top: 10px; }
@media (max-width: 600px) {
  .review-tip-summary { font-size: 16px; }
  .review-tip-content .lesson-signals { grid-template-columns: minmax(0, 1fr); }
  .review-tip-content .lesson-signals dd { margin: 0 0 8px; }
}
"""


def render_reading_listening_theory() -> dict[str, str]:
    """Theory-only summaries from five lessons; exercises are intentionally excluded."""
    document = json.loads((ROOT / "scripts/data/final-review-reading-listening-theory.json").read_text(encoding="utf-8"))
    rendered = {}
    for group in document["groups"]:
        cards = []
        for card in group["cards"]:
            steps = "<ol>" + "".join(f"<li>{esc(step)}</li>" for step in card["steps"]) + "</ol>"
            signals = '<dl class="lesson-signals">' + "".join(f'<dt lang="ja">{esc(jp)}</dt><dd>{esc(vi)}</dd>' for jp, vi in card.get("signals", [])) + '</dl>' if card.get("signals") else ""
            phrase_tables = []
            for phrase_group in card.get("phrase_groups", []):
                rows = "".join('<tr><td lang="ja" data-label="Cụm từ">' + esc(row["jp"]) + '</td><td data-label="Nghĩa">' + esc(row["meaning_vi"]) + '</td><td data-label="Lưu ý">' + esc(row["note_vi"]) + '</td></tr>' for row in phrase_group["rows"])
                phrase_tables.append('<table class="review-phrase-table"><caption>' + esc(phrase_group["title"]) + '</caption><thead><tr><th scope="col">Cụm từ</th><th scope="col">Nghĩa</th><th scope="col">Cách nhận diện / lưu ý</th></tr></thead><tbody>' + rows + '</tbody></table>')
            phrases = '<div class="review-phrase-tables"><h4>Cụm từ cần nhớ</h4>' + "".join(phrase_tables) + '</div>' if phrase_tables else ""
            if card.get("phrase_note"):
                phrases += '<p class="review-tip-note">' + esc(card["phrase_note"]) + '</p>'
            note = f'<p class="review-tip-note"><strong>Lưu ý:</strong> {esc(card["note"])}</p>' if card.get("note") else ""
            cards.append(f'<details class="lesson-card review-theory-card{ " has-phrases" if phrase_tables else "" }" id="{esc(card["id"])}">'
                         + f'<summary><strong>{esc(card["title"])}</strong><span class="review-tip-summary">{esc(card["summary"])}</span></summary>'
                         + '<div class="review-tip-content">' + steps + signals + phrases + note + '</div></details>')
        jumps = '<nav class="theory-jumps" aria-label="' + esc(group["title"]) + '">' + "".join(f'<a href="#{esc(c["id"])}">' + (f'Mondai {c["mondai"]}' if c.get("mondai") else esc(c["title"].split(":")[0])) + '</a>' for c in group["cards"]) + '</nav>'
        rendered[group["id"]] = f'<div class="review-theory-group"><h3>{esc(group["title"])}</h3>' + jumps + '<div class="lesson-grid">' + "".join(cards) + '</div></div>'
    return rendered


def fold_review_sections(markup: str) -> str:
    """Insert wrappers around balanced sections, preserving nested entry sections verbatim."""
    offsets = [0]
    for line in markup.splitlines(keepends=True):
        offsets.append(offsets[-1] + len(line))
    insertions = []

    class SectionParser(HTMLParser):
        def __init__(self):
            super().__init__(convert_charrefs=False)
            self.sections = []

        def position(self):
            line, column = self.getpos()
            return offsets[line - 1] + column

        def handle_starttag(self, tag, attrs):
            if tag == "section":
                section_id = dict(attrs).get("id", "")
                self.sections.append({"fold": section_id.startswith("sec-"), "heading": False})
            elif tag == "h2" and self.sections and self.sections[-1]["fold"]:
                section = self.sections[-1]
                if section["heading"]:
                    raise ValueError("Numbered section has more than one h2")
                section["heading"] = True
                insertions.append((self.position(), '<details class="review-section" open><summary class="review-section-title">'))

        def handle_endtag(self, tag):
            if tag == "h2" and self.sections and self.sections[-1]["fold"]:
                insertions.append((self.position() + len("</h2>"), '</summary><div class="review-section-content">'))
            elif tag == "section":
                if not self.sections:
                    raise ValueError("Unmatched section closing tag")
                section = self.sections.pop()
                if section["fold"]:
                    if not section["heading"]:
                        raise ValueError("Numbered section needs a heading")
                    insertions.append((self.position(), '</div></details>'))

    parser = SectionParser()
    parser.feed(markup)
    parser.close()
    if parser.sections:
        raise ValueError("Unclosed section")
    for position, text in sorted(insertions, reverse=True):
        markup = markup[:position] + text + markup[position:]
    return markup


def build_html(bundle: dict, questions: list[dict]) -> str:
    tip_groups = render_review_tips()
    theory = render_reading_listening_theory()
    quiz_count = len(questions)
    rel = release_id()
    top100 = bundle.get("top100") or []
    top300 = bundle.get("top300_verified") or []
    reuse = bundle.get("reuse_meta") or []
    g10 = bundle.get("grammar_top10") or []
    conf = bundle.get("grammar_confusable") or []
    traps = bundle.get("kanji_trap_rules") or []
    tech = bundle.get("techniques") or {}
    disclaimer = bundle.get("disclaimer") or ""

    questions_by_ref = {q["exam_refs"][0]: q for q in questions}
    reuse_html = "".join(reuse_card(r, i + 1, questions_by_ref[r["ref"]]) for i, r in enumerate(reuse))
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

    missing_count = sum(1 for r in top100 if r.get("missing_from_day"))
    unsynced_count = sum(1 for r in top100 if not r.get("sync_targets"))
    reuse_kinds = {k: sum(1 for r in reuse if str(r.get("reuse_type", "")).startswith(k)) for k in ("A", "B", "C")}

    return fold_review_sections(f"""<!doctype html>
<html lang="vi">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
  <meta name="theme-color" content="#0b1729">
  <script src="./theme.js?v={rel}"></script>
  <link rel="stylesheet" href="./theme.css?v={rel}">
  <link rel="icon" type="image/svg+xml" href="./icon.svg">
  <title>Tổng ôn trước giờ thi · JLPT N3</title>
  <link rel="stylesheet" href="./exam-final-review.css?v={rel}-tips-9">
  <script type="module" src="./exam-final-review.js?v={rel}-sections-3"></script>
  <script src="./register-sw.js" defer></script>
  <link rel="stylesheet" href="./exam-review-header.css?v={rel}-compact-1">
  <script src="./exam-review-header.js?v={rel}-compact-1" defer></script>
</head>
<body>
  <header class="review-header">
    <a class="review-back" href="./exam-prep.html">← Ôn tủ trước thi</a>
    <h1>Tổng ôn trước giờ thi</h1>
    <p class="disclaimer">{esc(disclaimer)}</p>
    <nav class="review-jumps" aria-label="Mục ôn">
      <a href="#sec-plan">0. Kế hoạch giữ điểm</a>
      <a href="#sec-top100">1. Từ vựng</a>
      <a href="#sec-reuse">2. Kiến thức từng hỏi lại</a>
      <a href="#sec-grammar">3. Ngữ pháp</a>
      <a href="#sec-traps">4. Bẫy Kanji, từ vựng</a>
      <a href="#sec-tech">5. Đọc hiểu</a>\n      <a href="#sec-listening">6. Nghe hiểu</a>
      <a href="#sec-star-tips">7. Bài ★</a>
      <a href="#sec-practice">8. Luyện {quiz_count} câu</a>
    </nav>
  </header>
  <main>
    <section id="sec-plan" class="block study-guide" aria-label="Kế hoạch ôn sát ngày thi">
      <h2>0. Kế hoạch giữ điểm sát ngày thi</h2>
      <p class="review-plan-lead"><strong>Ưu tiên phần yếu, sửa câu sai, bảo vệ cả đọc và nghe.</strong> Mẹo giúp xử lý câu hỏi; không bảo đảm đỗ.</p>
      <ol class="review-plan-steps"><li><a href="#sec-top100">Tự nhớ từ chưa thuộc</a> → kiểm tra cách đọc, nghĩa và cụm đi kèm.</li><li><a href="#sec-practice">Làm câu luyện, sửa lỗi</a> → chọn trước, xem giải thích sau; không học thuộc vị trí đáp án.</li><li><a href="#sec-grammar">Rà ngữ pháp</a> → <a href="#sec-tech">đọc</a> → <a href="#sec-listening">nghe</a> → <a href="#sec-star-tips">bài ★</a>; dành lượt cuối cho phần yếu nhất.</li></ol>
      <p class="lede">N3 cần tổng từ 95/180 và từng phần tính điểm từ 19/60. Đây là điểm quy đổi, không phải số câu đúng. Mở các thẻ dưới để xem kế hoạch; chạm tiêu đề mỗi mục để thu gọn.</p>
      {tip_groups["exam-strategy"]}
      <details class="review-help"><summary>Nguồn cấu trúc và cách tính điểm</summary><p><a href="https://www.jlpt.jp/e/guideline/results.html">Ngưỡng đạt</a> · <a href="https://www.jlpt.jp/e/about/points.html">Điểm quy đổi</a> · <a href="https://www.jlpt.jp/e/guideline/testsections.html">Cấu trúc và thời lượng</a> · <a href="https://www.jlpt.jp/e/samples/sampleindex.html">Bài mẫu JLPT</a>. Chiến thuật chia phút và ví dụ trên trang là gợi ý ôn tập, không phải hướng dẫn chấm điểm chính thức.</p></details>
    </section>
    <section id="sec-top100" class="block">
      <h2>1. 100 từ vựng ưu tiên</h2>
    <p class="review-known-count" aria-live="polite"></p>
    <div class="filter-bar" role="toolbar" aria-label="Bộ lọc">
      <button type="button" class="filter-chip is-active" data-filter="all">Tất cả</button>
      <button type="button" class="filter-chip" data-filter="top100">Top 100</button>
      <button type="button" class="filter-chip" data-filter="top300">Top 101–300 đã kiểm chứng ({len(top300)})</button>
      <button type="button" class="filter-chip" data-filter="missing">Thiếu ở Ngày 1–3 ({missing_count})</button>
      <button type="button" class="filter-chip" data-filter="unsynced">Chưa đồng bộ ({unsynced_count})</button>
      <button type="button" class="filter-chip" data-filter="unknown">Chưa thuộc</button>
      <button type="button" class="filter-chip" data-filter="known">Đã thuộc</button>
    </div>
    <details class="review-help"><summary>Giải thích bộ lọc</summary><p class="disclaimer">Thiếu ở Ngày 1–3: không tìm thấy mặt chữ trong danh sách Ngày 1–3. Chưa đồng bộ: chưa có liên kết chính xác (gồm cả mục thiếu), nên "Đã nhớ" chỉ lưu ở trang này.</p></details>
      <div class="entry-list" data-list="top100">{top100_html}</div>
    </section>
  <section id="sec-top300" class="block" hidden>
      <h2>1b. Top 101–300 · {len(top300)} mục đã kiểm chứng khớp Ngày 1–3</h2>
      <p class="lede">Chỉ hiển thị mục đã đối chiếu chính xác; mục chưa kiểm chứng không được thêm để đủ 200.</p>
      <div class="entry-list" data-list="top300">{top300_html}</div>
    </section>
    <section id="sec-reuse" class="block">
      <h2>2. Kiến thức từng được hỏi lại ({len(reuse)})</h2>
      <p class="lede">{len(reuse)} trường hợp kiến thức từng được hỏi lại trong các bản đề. Làm bài luyện trước, rồi mở ví dụ và giải thích để củng cố.</p>
      <p><a class="review-cta" href="./study.html#final-review-quiz">Bắt đầu {len(reuse)} câu luyện →</a></p>
      <details class="review-help"><summary>Các dạng lặp lại nghĩa là gì?</summary><ul><li>{reuse_kinds["A"]} trường hợp: câu hỏi từng xuất hiện giống nguyên văn.</li><li>{reuse_kinds["B"]} trường hợp: cùng câu hỏi nhưng thay đổi phương án lựa chọn.</li><li>{reuse_kinds["C"]} trường hợp: cùng từ và bộ phương án nhưng đổi câu ví dụ.</li></ul><p>Thống kê dựa trên bản đề gõ lại của bên thứ ba, không chứng minh ban tổ chức dùng lại đề. Câu luyện trên web do AI biên soạn, chưa có người review, không phải đề gốc.</p></details>
      <div class="reuse-grid">{reuse_html}</div>
    </section>
    <section id="sec-grammar" class="block">
      <h2>3. 10 nhóm ngữ pháp ưu tiên</h2>
      <p>Đọc câu, xác định quan hệ giữa hai vế và chủ thể thực hiện; kiểm tra cấu trúc trước khi chọn đáp án.</p>
      <div class="lesson-grid"><article class="lesson-card"><h3 lang="ja">～ても／～でも</h3><p><strong>Dù… vẫn…</strong></p><p><strong>Cấu trúc:</strong> Vて＋も／Aい bỏ い＋くても／Aな・N＋でも</p><p class="lesson-jp" lang="ja">雨が降っても、行きます。</p><p>Dù trời mưa, tôi vẫn đi.</p><details><summary>Phân biệt và cách chọn đáp án</summary><p>～たら nêu điều kiện dẫn đến kết quả; ～ても nhấn mạnh kết quả không đổi.</p></details></article>
<article class="lesson-card"><h3 lang="ja">でも・けれども・だが</h3><p><strong>Nhưng, tuy nhiên</strong></p><p><strong>Cấu trúc:</strong> でも・だが nối hai câu; けれども có thể nối hai vế.</p><p class="lesson-jp" lang="ja">この店は高い。でも、おいしい。</p><p>Quán này đắt. Nhưng đồ ăn ngon.</p><details><summary>Phân biệt và cách chọn đáp án</summary><p>だから chỉ kết quả, không phải đối lập. だが thường gặp trong văn viết.</p></details></article>
<article class="lesson-card"><h3 lang="ja">～てくれる／～てくださる</h3><p><strong>Ai đó làm giúp mình</strong></p><p><strong>Cấu trúc:</strong> Người giúp が + người nhận に + Vて＋くれる／くださる</p><p class="lesson-jp" lang="ja">友達が宿題を手伝ってくれた。</p><p>Bạn đã giúp tôi làm bài tập.</p><details><summary>Phân biệt và cách chọn đáp án</summary><p>Chủ ngữ là người giúp; くださる là cách nói kính trọng.</p></details></article>
<article class="lesson-card"><h3 lang="ja">～てしまう／～ちゃう</h3><p><strong>Làm xong; lỡ làm</strong></p><p><strong>Cấu trúc:</strong> Vて＋しまう; khẩu ngữ て→ちゃう、で→じゃう</p><p class="lesson-jp" lang="ja">財布を忘れてしまった。</p><p>Tôi lỡ quên ví.</p><details><summary>Phân biệt và cách chọn đáp án</summary><p>～ておく là chuẩn bị trước; ～てみる là thử làm.</p></details></article>
<article class="lesson-card"><h3 lang="ja">～そうだ（様態）</h3><p><strong>Trông có vẻ; có dấu hiệu sắp…</strong></p><p><strong>Cấu trúc:</strong> Vます bỏ ます／Aい bỏ い／Aな bỏ な＋そうだ; いい→よさそう、ない→なさそう</p><p class="lesson-jp" lang="ja">雨が降りそうだ。</p><p>Trời có vẻ sắp mưa.</p><details><summary>Phân biệt và cách chọn đáp án</summary><p>雨が降るそうだ là nghe nói trời sẽ mưa; dạng truyền đạt dùng thể thông thường.</p></details></article>
<article class="lesson-card"><h3 lang="ja">～させる</h3><p><strong>Bắt hoặc cho phép làm</strong></p><p><strong>Cấu trúc:</strong> Nhóm I: hàng a＋せる (う→わせる); nhóm II: bỏ る＋させる; する→させる、来る→来させる</p><p class="lesson-jp" lang="ja">母は弟に野菜を食べさせる。</p><p>Mẹ bắt em trai ăn rau.</p><details><summary>Phân biệt và cách chọn đáp án</summary><p>～させられる: bị bắt làm. Chú ý chủ thể và người thực hiện.</p></details></article>
<article class="lesson-card"><h3 lang="ja">～だけ／～だけで</h3><p><strong>Chỉ; chỉ cần</strong></p><p><strong>Cấu trúc:</strong> N／V thể thông thường＋だけ（で）</p><p class="lesson-jp" lang="ja">見るだけで分かる。</p><p>Chỉ cần nhìn là hiểu.</p><details><summary>Phân biệt và cách chọn đáp án</summary><p>～しか đi với phủ định: 100円しかない = chỉ có 100 yên.</p></details></article>
<article class="lesson-card"><h3 lang="ja">～てみる</h3><p><strong>Thử làm</strong></p><p><strong>Cấu trúc:</strong> Vて＋みる</p><p class="lesson-jp" lang="ja">この料理を食べてみます。</p><p>Tôi sẽ ăn thử món này.</p><details><summary>Phân biệt và cách chọn đáp án</summary><p>～ておく: làm trước; ～てしまう: hoàn thành hoặc lỡ làm.</p></details></article>
<article class="lesson-card"><h3 lang="ja">～てもらう／～ていただく</h3><p><strong>Được ai đó làm giúp</strong></p><p><strong>Cấu trúc:</strong> Người nhận は／が + người giúp に＋Vて＋もらう／いただく</p><p class="lesson-jp" lang="ja">私は友達に宿題を手伝ってもらった。</p><p>Tôi được bạn giúp làm bài tập.</p><details><summary>Phân biệt và cách chọn đáp án</summary><p>～てくれる lấy người giúp làm chủ ngữ; いただく khiêm nhường.</p></details></article>
<article class="lesson-card"><h3 lang="ja">～ていく／～てくる</h3><p><strong>Đi xa/đến gần; thay đổi theo thời gian</strong></p><p><strong>Cấu trúc:</strong> Vて＋いく／くる</p><p class="lesson-jp" lang="ja">これから寒くなっていく。今まで少しずつ寒くなってきた。</p><p>Từ nay sẽ lạnh dần. Cho đến nay trời đã lạnh dần.</p><details><summary>Phân biệt và cách chọn đáp án</summary><p>Chú ý mốc thời gian: これから hướng tới tương lai; 今まで hướng tới hiện tại.</p></details></article></div>
      <article class="lesson-card"><h3>Phân biệt kính ngữ và khiêm nhường</h3><p class="lesson-jp" lang="ja">先生がいらっしゃる。／私が伺う。</p><p>Thầy/cô đến. / Tôi đến thăm. 尊敬語 nâng người thực hiện hành động; 謙譲語 hạ mình hoặc người thuộc phía mình khi nói với đối tượng được tôn trọng.</p><p><strong>Bẫy:</strong> Xác định ai thực hiện hành động trước khi chọn.</p></article>
      {render_condensed_grammar()}
      {tip_groups["grammar-checks"]}
      <p><a href="./study.html#grammar-day-4">Ôn 50 mẫu ngữ pháp</a> · <a href="./study.html#grammar-day-4-quiz">Luyện 50 câu</a></p>
    </section>
    <section id="sec-traps" class="block">
      <h2>4. Bẫy Kanji và từ vựng</h2>
      <div class="lesson-grid"><article class="lesson-card"><h3>1. Trường âm và âm đục</h3><p class="lesson-jp" lang="ja">努力 → どりょく (không phải どりょうく); 準備 → じゅんび (không phải じゅんひ).</p><p>Nhớ cả cách đọc của từ ghép; không tự thêm âm kéo dài hoặc dấu đục.</p></article>
<article class="lesson-card"><h3>2. Cùng âm, khác chữ</h3><p class="lesson-jp" lang="ja">以外 = ngoài, ngoại trừ; 意外 = bất ngờ. 日曜日以外は働く。</p><p>Tôi làm việc trừ Chủ nhật. Chọn chữ theo nghĩa cả câu.</p></article>
<article class="lesson-card"><h3>3. Từ gần nghĩa</h3><p class="lesson-jp" lang="ja">楽な仕事 = việc nhẹ nhàng, ít vất vả; 簡単な問題 = bài dễ.</p><p>Hai từ gần nghĩa trong một số ngữ cảnh, không thay thế được mọi lúc.</p></article>
<article class="lesson-card"><h3>4. Tự động từ và tha động từ</h3><p class="lesson-jp" lang="ja">ドアが開く。／ドアを開ける。</p><p>Cửa mở. / Mở cửa. Xem chủ thể và tân ngữ, không chỉ dựa vào trợ từ.</p></article>
<article class="lesson-card"><h3>5. Cụm từ thường đi cùng nhau</h3><p class="lesson-jp" lang="ja">約束を守る／電車に乗る／薬を飲む</p><p>Giữ lời hứa / lên tàu / uống thuốc. Học cả cụm để chọn cách dùng đúng.</p></article></div>
      {tip_groups["collocations"]}
      <p><a href="./exam-kanji-day-1.html">Luyện Kanji</a> · <a href="./exam-usage-day-3.html">Luyện cách dùng từ</a></p>
    </section>
    <section id="sec-tech" class="block">
      <h2>5. Đọc hiểu · Lý thuyết theo dạng bài</h2>
      <p class="lede">Tổng hợp lý thuyết từ 5 buổi học; không kèm bài tập. Đọc được đánh số Mondai 4–7 trong phần Ngữ pháp · Đọc hiểu. Mở từng thẻ để xem các bước và dấu hiệu cần nghe/đọc.</p>
      {theory["reading-method"]}
      {theory["reading-mondai"]}
      <details class="review-theory-more"><summary>Mẹo đọc bổ sung theo câu hỏi và ví dụ đã có</summary>
      <article class="lesson-card"><h3>Tìm ý tương đương, không chỉ tìm từ giống nhau</h3><p class="lesson-jp" lang="ja">この店は少し高いが、料理がおいしいので、よく行きます。</p><p>Quán này hơi đắt, nhưng vì đồ ăn ngon nên tôi thường đến.</p><p><strong>Câu hỏi:</strong> Vì sao người viết thường đến quán?</p><ol lang="ja"><li>値段が安いから。</li><li>料理の味がいいから。</li><li>店が近いから。</li><li>店が有名だから。</li></ol><details><summary>Xem đáp án và cách loại bẫy</summary><p><strong>Đáp án 2.</strong> 料理の味がいい diễn đạt lại 料理がおいしい. Đáp án 1 trái với 少し高い; 3 và 4 không có căn cứ.</p></details></article>
      <article class="lesson-card"><h3>Từ nối và dấu hiệu cần chú ý</h3><dl class="lesson-signals"><dt lang="ja">しかし・ところが</dt><dd>Ý đối lập; đọc cả hai vế.</dd><dt lang="ja">つまり・要するに</dt><dd>Tóm tắt hoặc diễn đạt lại ý chính.</dd><dt lang="ja">たとえば</dt><dd>Ví dụ minh họa, không nhất thiết là kết luận.</dd><dt lang="ja">なぜなら</dt><dd>Giải thích nguyên nhân.</dd><dt lang="ja">したがって</dt><dd>Kết quả, kết luận.</dd><dt lang="ja">ただし</dt><dd>Điều kiện bổ sung hoặc ngoại lệ.</dd></dl><p><strong>Cách làm:</strong> Đọc câu hỏi, tìm đoạn chứa căn cứ, đọc thêm câu trước/sau, kiểm tra từng lựa chọn. Không chọn chỉ vì trùng từ.</p></article>
      {tip_groups["reading-questions"]}
      {tip_groups["reading-evidence"]}
      </details>
      </section>
    <section id="sec-listening" class="block">
      <h2>6. Nghe hiểu · Lý thuyết theo Mondai</h2>
      <p class="lede">SS chia Nghe thành Mondai 1–5, mỗi buổi một dạng. Số Mondai của Nghe độc lập với số Mondai trong phần Ngữ pháp · Đọc hiểu.</p>
      {theory["listening-mondai"]}
      <details class="review-theory-more"><summary>Mẹo nghe bổ sung và ví dụ đã có</summary>
      <article class="lesson-card"><h3>Bẫy thay đổi quyết định</h3><p class="lesson-jp" lang="ja">A：明日は10時に会いましょうか。<br>B：10時はちょっと…。11時なら大丈夫です。<br>A：じゃあ、11時にしましょう。</p><p>A đề xuất 10 giờ, B không tiện và đề nghị 11 giờ. A đồng ý.</p><details><summary>Hai người quyết định gặp lúc mấy giờ?</summary><p><strong>11 giờ.</strong> Không chọn ngay thông tin đầu tiên; chú ý lời từ chối và quyết định cuối cùng.</p></details></article>
      <article class="lesson-card"><h3>Nhận diện yêu cầu và thứ tự hành động</h3><dl class="lesson-signals"><dt lang="ja">～なくてもいい</dt><dd>Không cần làm.</dd><dt lang="ja">～なければならない</dt><dd>Phải làm.</dd><dt lang="ja">まだ／もう</dt><dd>Chưa, vẫn còn / đã, rồi (tùy ngữ cảnh).</dd><dt lang="ja">先に／～てから</dt><dd>Làm trước / làm sau khi hoàn thành việc khác.</dd><dt lang="ja">けど・でも・じゃあ</dt><dd>Có thể chuyển ý hoặc đưa ra quyết định; nghe tiếp.</dd></dl><p><strong>Cách làm:</strong> Xác định câu hỏi hỏi ai, làm gì, khi nào; ghi nhớ thay đổi và điều kiện. Không đoán theo vị trí đáp án.</p></article>
      {tip_groups["listening-functions"]}
      </details>
    </section>
    {tip_groups["star"]}
    <section id="sec-practice" class="block">
      <h2>8. Luyện {quiz_count} câu và sửa lỗi</h2>
      <p>Chọn trước khi xem giải thích. Sau lượt đầu, lọc Câu sai để làm lại; đối chiếu lý do của từng lựa chọn.</p>
      <p><a class="review-cta" href="./study.html#final-review-quiz">Luyện {quiz_count} câu →</a></p>
      <p class="lede">Đây là bộ ôn tập biên soạn, không phải đề thi thử đủ ba kỹ năng. Để luyện nghe và đọc theo định dạng, dùng bài mẫu chính thức ở mục 0.</p>
    </section>
  </main>
</body>
</html>
""")


def build_js() -> str:
    rel = release_id()
    # Số lượng (Top 100, thiếu, chưa đồng bộ) đọc từ DOM — không hardcode trong JS.
    return f"""import {{ KNOWN_KEY, loadStudyKnown, patchStudyKnown }} from './study-storage.js?v={rel}';
import {{ isEntryKnown, parseSyncTargets, setEntryKnown }} from './exam-final-review-sync.js?v={rel}';

const topicId = 'exam-final-review';
const filterChips = [...document.querySelectorAll('.filter-chip')];
const counter = document.querySelector('.review-known-count');
const secTop300 = document.querySelector('#sec-top300');
let activeFilter = 'all';

const allEntries = () => [...document.querySelectorAll('.entry')];
const targetsOf = entry => parseSyncTargets(entry.dataset.syncTargets);
const knownOf = (all, entry) => isEntryKnown(all, topicId, entry.id, targetsOf(entry));

function applyFilter() {{
  const all = loadStudyKnown();
  for (const entry of allEntries()) {{
    const section = entry.dataset.section || 'top100';
    const known = knownOf(all, entry);
    let show = section === 'top100';
    if (activeFilter === 'top300') show = section === 'top300';
    else if (activeFilter === 'missing') show = section === 'top100' && entry.dataset.missing === '1';
    else if (activeFilter === 'unsynced') show = section === 'top100' && entry.dataset.unsynced === '1';
    else if (activeFilter === 'known') show = section === 'top100' && known;
    else if (activeFilter === 'unknown') show = section === 'top100' && !known;
    entry.hidden = !show;
  }}
  if (secTop300) secTop300.hidden = activeFilter !== 'top300';
}}

function updateCount() {{
  const all = loadStudyKnown();
  const top = allEntries().filter(e => e.dataset.section === 'top100');
  const known = top.filter(e => knownOf(all, e)).length;
  const missing = top.filter(e => e.dataset.missing === '1').length;
  const unsynced = top.filter(e => e.dataset.unsynced === '1').length;
  counter.textContent = `Đã nhớ Top 100: ${{known}} / ${{top.length}} · Thiếu ở Ngày 1–3: ${{missing}} · Chưa đồng bộ: ${{unsynced}}`;
}}

for (const entry of allEntries()) {{
  const input = entry.querySelector('.review-known-toggle input');
  if (!input) continue;
  input.addEventListener('change', () => {{
    entry.classList.toggle('is-known', input.checked);
    setEntryKnown(patchStudyKnown, topicId, entry.id, targetsOf(entry), input.checked);
    updateCount();
    if (activeFilter === 'known' || activeFilter === 'unknown') applyFilter();
  }});
}}

function restore() {{
  const all = loadStudyKnown();
  for (const entry of allEntries()) {{
    const on = knownOf(all, entry);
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
// Measure wrapped headings so nested links land below both sticky bars.
function setupReviewSectionHeaders() {{
  const headings = [...document.querySelectorAll('.review-section > .review-section-title')];
  const measure = heading => {{
    const height = heading.offsetHeight;
    if (height > 0) heading.parentElement.style.setProperty('--review-section-title-height', height + 'px');
  }};
  headings.forEach(measure);
  if ('ResizeObserver' in window) {{
    const observer = new ResizeObserver(entries => entries.forEach(entry => measure(entry.target)));
    headings.forEach(heading => observer.observe(heading));
  }} else {{
    window.addEventListener('resize', () => headings.forEach(measure));
  }}
}}
setupReviewSectionHeaders();
// Numbered section navigation: open the destination before the browser scrolls.
function openReviewTarget(hash) {{
  if (!hash || !hash.startsWith('#')) return null;
  let id;
  try {{ id = decodeURIComponent(hash.slice(1)); }} catch {{ return null; }}
  const target = document.getElementById(id);
  if (!target) return null;
  if (target.tagName === 'DETAILS') target.open = true;
  const own = target.querySelector(':scope > .review-section');
  if (own) own.open = true;
  for (let parent = target.parentElement; parent; parent = parent.parentElement) {{
    if (parent.tagName === 'DETAILS') parent.open = true;
  }}
  return target;
}}
function revealReviewHash() {{
  const target = openReviewTarget(window.location.hash);
  if (target) requestAnimationFrame(() => target.scrollIntoView({{ block: 'start' }}));
}}
document.addEventListener('click', event => {{
  const link = event.target.closest('a[href^="#"]');
  if (link) openReviewTarget(link.getAttribute('href'));
}});
document.addEventListener('change', event => {{
  if (event.target.matches('.review-jump-label select')) openReviewTarget(event.target.value);
}}, true);
window.addEventListener('hashchange', revealReviewHash);
revealReviewHash();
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
.tag-unsynced { background: var(--line); color: var(--muted); }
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

/* Study-first layout */
.review-header { position: static; }
.study-guide { padding: 12px 0; }
.study-guide h2 { font-size: 19px; margin: 0; }
.study-guide ol { padding-left: 1.4em; margin: 8px 0; }
.study-guide li { margin: 6px 0; }
.study-guide a, .block a { color: var(--accent); }
.review-cta { display: inline-block; padding: 10px 0; font-weight: 700; }
.review-help { margin: 8px 0; font-size: 14px; }
.review-help summary, .reuse-card summary { cursor: pointer; color: var(--accent); padding: 6px 0; }
.reuse-card h3, .entry .lemma-words { font-size: 22px; }
.review-example { font-size: 18px; }
.entry .meaning { font-size: 16px; }
.entry[hidden], .block[hidden] { display: none !important; }
.block { scroll-margin-top: 16px; }
.data-table { overflow-wrap: anywhere; }
.lesson-grid { display:grid; gap:12px; }
.lesson-card { background:var(--card); border:1px solid var(--line); border-radius:12px; padding:14px; margin:10px 0; min-width:0; overflow-wrap:anywhere; }
.lesson-grid .lesson-card { margin:0; }
.lesson-card h3 { font-size:18px; margin:0 0 8px; }
.lesson-card p { margin:6px 0; font-size:16px; line-height:1.65; }
.lesson-card .lesson-jp { font-size:20px; font-weight:600; line-height:1.8; }
.lesson-card summary { cursor:pointer; color:var(--accent); padding:8px 0; }
.lesson-signals dt { font-size:18px; font-weight:650; margin-top:10px; }
.lesson-signals dd { margin:2px 0 0; }
#sec-listening { margin-top:28px; }
@media(min-width:900px){ .lesson-grid { grid-template-columns:repeat(2,minmax(0,1fr)); } }

/* Match Day 1 typography and preserve the unannotated Japanese face for recall. */
.entry .lemma-words { display:inline-flex; flex-wrap:wrap; align-items:baseline; gap:4px 8px; min-width:0; max-width:100%; line-height:1.75; font-size:22px; }
.entry .lemma-words > ruby, .entry .lemma-words > span[lang="ja"] { font-weight:700; overflow-wrap:anywhere; }
.entry .lemma-words > ruby rt { font-size:.61em; font-weight:400; }
.entry .lemma-words > .lemma-plain { font-weight:400; color:var(--muted); }
.entry .body { grid-template-columns:minmax(0,1fr) auto; }
.entry .meaning { overflow-wrap:anywhere; }
.entry .tag { max-width:100%; overflow-wrap:anywhere; }
.review-known-toggle input { width:18px; height:18px; margin:0; accent-color:var(--green); }
@media screen and (max-width:899px) {
  .entry { grid-template-columns:25px minmax(0,1fr); gap:7px; padding:10px 12px; }
  .entry .no { font-size:14px; padding-top:12px; }
  .entry .lemma-words { font-size:28px; }
  .entry .meaning { font-size:17px; line-height:1.5; }
  .review-known-toggle { font-size:13px; }
  .reuse-card h3 { font-size:28px; }
  .review-example, .lesson-card .lesson-jp { font-size:24px; }
  .lesson-card p { font-size:17px; }
}

""" + TIP_CARD_CSS + CONDENSED_GRAMMAR_CSS


def parse_ruby(markup: str, *, bare_target: str = "") -> tuple[str, list[dict]]:
    """`{漢字|よみ}` → (text, segments). Kanji ngoài ruby chỉ được phép trong mục tiêu câu Kanji."""
    segments: list[dict] = []
    pos = 0
    for m in RUBY.finditer(markup):
        if m.start() > pos:
            segments.append({"text": markup[pos:m.start()]})
        segments.append({"text": m.group(1), "reading": m.group(2)})
        pos = m.end()
    if pos < len(markup):
        segments.append({"text": markup[pos:]})
    text = "".join(seg["text"] for seg in segments)
    allowed = set(bare_target)
    for seg in segments:
        if "reading" not in seg and any(KANJI.match(ch) and ch not in allowed for ch in seg["text"]):
            raise SystemExit(f"Kanji thiếu furigana: {seg['text']!r} trong {markup!r}")
    return text, segments


def apply_curation(items: list[dict], curation: dict) -> list[dict]:
    """Ghép overlay biên soạn theo ID. Thiếu/thừa ID hoặc thiếu giải thích → dừng build."""
    overlay = curation["items"]
    ids = [item["id"] for item in items]
    if sorted(ids) != sorted(overlay):
        raise SystemExit(f"Overlay không khớp ID: thiếu {set(ids) - set(overlay)}, thừa {set(overlay) - set(ids)}")
    out: list[dict] = []
    for item in items:
        cur = overlay[item["id"]]
        subtype = item["subtype"]
        texts = [c[0] for c in cur["choices"]]
        if len(texts) != 4 or len(set(texts)) != 4 or texts.count(cur["answer"]) != 1:
            raise SystemExit(f"{item['id']}: cần 4 phương án khác nhau và đúng một đáp án")
        if any(len(c[1].strip()) < 15 for c in cur["choices"]):
            raise SystemExit(f"{item['id']}: giải thích phương án quá ngắn")
        key = str(texts.index(cur["answer"]) + 1)
        target = cur.get("target") or ""
        marked = re.search(r"＿([^＿\s★]+)＿", re.sub(r"\{([^{}|]+)\|[^{}|]+\}", r"\1", cur["stem"]))
        if not target:
            target = marked.group(1) if marked else ("（　）" if "（　）" in cur["stem"] else "")
        bare = target if subtype in KANJI_SUBTYPES else ""
        stem, stem_ruby = parse_ruby(cur["stem"], bare_target=bare)
        new = dict(item)
        new.update({
            "stem_jp": stem,
            "stem_ruby": stem_ruby,
            "stem_gloss_vi": cur["vi"],
            "target": cur["answer"] if subtype == "star_rearrange" else target,
            "choices": [{"key": str(i + 1), "text_jp": t} for i, t in enumerate(texts)],
            "correct_answer": key,
            "review_status": curation["review_status"],
            "stem_rewritten": bool(cur.get("rewritten")),
            "choice_analyses": [
                {"key": str(i + 1), "text_jp": t, "status": "correct" if str(i + 1) == key else "wrong", "reason_vi": r}
                for i, (t, r) in enumerate(cur["choices"])
            ],
        })
        if cur.get("duplicate_of"):
            new["duplicate_of"] = cur["duplicate_of"]
            new["duplicate_reason"] = cur["duplicate_reason"]
        if subtype == "star_rearrange":
            order = [str(texts.index(t) + 1) for t in cur["correct_order"]]
            completed, completed_ruby = parse_ruby(cur["completed"])
            new.update({
                "star_position": cur["star_position"],
                "correct_order": order,
                "completed_jp": completed,
                "completed_ruby": completed_ruby,
                "completed_vi": cur["vi"],
                "grammar_points": cur["grammar_points"],
            })
            if order[cur["star_position"] - 1] != key:
                raise SystemExit(f"{item['id']}: đáp án ★ không khớp thứ tự")
        refs = " ← ".join(item.get("exam_refs") or [])
        note = "Câu viết mới (không dùng nguyên văn đề); " if cur.get("rewritten") else ""
        new["explanation"] = (
            f"Câu luyện tập biên soạn (không phải đề gốc). {note}Đáp án: {key}. {cur['answer']}.\n"
            f"Dịch: {cur['vi']}\n"
            f"Tham chiếu kiến thức: {refs}. Nguồn đáp án câu gốc (tham khảo): {item.get('historical_answer_source', '')}."
        )
        out.append(new)
    stems = [i["stem_jp"] for i in out]
    if len(set(stems)) != len(stems):
        raise SystemExit("Có câu Tổng ôn trùng đề")
    return out


def main() -> None:
    if not BUNDLE.is_file() or not COMPILED.is_file():
        raise SystemExit("Run scripts/gen_final_review_data.py locally first (commits scripts/data/*.json).")
    bundle = json.loads(BUNDLE.read_text(encoding="utf-8"))
    compiled = json.loads(COMPILED.read_text(encoding="utf-8"))
    curation = json.loads(CURATION.read_text(encoding="utf-8"))
    items = apply_curation(compiled["items"], curation)
    rel = release_id()
    quiz_doc = {
        "schema_version": "1.1",
        "document_id": "final-review-quiz",
        "title": f"Tổng ôn — {len(items)} câu tái dùng (biên soạn)",
        "type": "practice",
        "level": "N3",
        "content_source": "compiled_practice",
        "review_status": curation["review_status"],
        "produced_at": datetime.now(timezone.utc).isoformat(),
        "producer": "scripts/build-final-review.py",
        "item_count": len(items),
        "notes": [
            "Câu luyện tập biên soạn; answer_source=ai_compiled.",
            "Câu trùng nguyên văn / cùng câu đề đã được viết lại; không đăng nguyên văn đề.",
            "Nguồn đáp án gốc chỉ tham khảo trong giải thích.",
        ],
        "items": items,
    }
    out_json = ROOT / "study-data" / "final-review-quiz.json"
    out_json.write_text(json.dumps(quiz_doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (ROOT / "exam-final-review.html").write_text(build_html(bundle, items), encoding="utf-8")
    (ROOT / "exam-final-review.js").write_text(build_js(), encoding="utf-8")
    (ROOT / "exam-final-review.css").write_text(build_css(), encoding="utf-8")
    print(f"wrote final-review-quiz.json ({len(items)}), exam-final-review.* (release {rel})")


if __name__ == "__main__":
    main()
