#!/usr/bin/env python3
"""Extract Day 1 Kanji list from the answer PDF and build the review HTML."""
from __future__ import annotations

import html
import json
import os
import re
import unicodedata
from datetime import datetime, timezone
from pathlib import Path

from pypdf import PdfReader

ROOT = Path(__file__).resolve().parent.parent
SOURCE_NAME = "ĐÁP ÁN 300 KANJI N3 TRÚNG TỦ - CHỐNG LIỆT.pdf"


def resolve_pdf_dir() -> Path:
    env = os.environ.get("N3_KANJI_DAY1_PDF_DIR", "").strip()
    candidates = []
    if env:
        candidates.append(Path(env).expanduser())
    candidates.append(ROOT / "study-materials" / "kanji-day-1")
    for path in candidates:
        if path.is_dir() and list(path.glob("*300*KANJI*.pdf")):
            return path
    raise SystemExit("Missing kanji day-1 PDF dir. Set N3_KANJI_DAY1_PDF_DIR")
EXPECTED_COUNT = 282
ITEM_RE = re.compile(
    r"^(\d+)\.\s*(.+?)（(.+?)）\s*-\s*(.+?):\s*(.+?)\s*-\s*Xuất hiện:\s*(\d+)\s*$"
)
# Kangxi radicals that do not NFKC-map cleanly for Japanese display.
RADICAL_FIX = {
    "⻑": "長",
    "⻭": "歯",
}
JP_AFTER_NFKC = {
    "黑": "黒",
}


def find_pdf() -> Path:
    pdf_dir = resolve_pdf_dir()
    hits = sorted(pdf_dir.glob("*300*KANJI*.pdf"))
    if not hits:
        raise SystemExit(f"No 300-kanji PDF in {pdf_dir}")
    return hits[0]


def upper_hv(syllable: str) -> str:
    """One HV syllable → FULL UPPERCASE (exam-prep / N3 rule)."""
    s = syllable.strip()
    if not s:
        return ""
    s = s.split()[0]
    return s.upper()


def upper_hv_phrase(text: str) -> str:
    return " ".join(upper_hv(part) for part in text.split() if part.strip())


def normalize_jp(text: str) -> str:
    out: list[str] = []
    for ch in text:
        ch = RADICAL_FIX.get(ch, ch)
        ch = unicodedata.normalize("NFKC", ch)
        ch = JP_AFTER_NFKC.get(ch, ch)
        out.append(ch)
    return "".join(out)


def parse_items(pdf: Path) -> list[dict]:
    reader = PdfReader(str(pdf))
    raw = "\n".join((page.extract_text() or "") for page in reader.pages)
    # Fix wrapped "Xuất hiện:" lines (e.g. #152).
    raw = re.sub(r"Xuất hiện:\s*\n\s*(\d+)", r"Xuất hiện: \1", raw)
    lines = [line.strip() for line in raw.splitlines() if line.strip()]

    items: list[dict] = []
    for line in lines:
        m = ITEM_RE.match(line)
        if not m:
            if re.match(r"^\d+\.", line):
                raise SystemExit(f"Cannot parse line: {line!r}")
            continue
        stt = int(m.group(1))
        lemma = normalize_jp(m.group(2).strip())
        reading = re.sub(r"\s+", "", m.group(3).strip())
        meaning = m.group(4).strip()
        han_viet = upper_hv_phrase(m.group(5).strip())
        xh = int(m.group(6))
        items.append(
            {
                "id": f"kanji-day-1-list-{stt:03d}",
                "stt": stt,
                "lemma_jp": lemma,
                "reading": reading,
                "han_viet": han_viet,
                "meaning_vi": meaning,
                "xh": xh,
                "source_file": SOURCE_NAME,
                "content_source": "pdf_text_extract",
                "needs_verify": False,
            }
        )

    by_stt = {item["stt"]: item for item in items}
    missing = [n for n in range(1, EXPECTED_COUNT + 1) if n not in by_stt]
    if missing:
        raise SystemExit(f"Missing STT: {missing}")
    if len(by_stt) != EXPECTED_COUNT:
        raise SystemExit(f"Expected {EXPECTED_COUNT}, got {len(by_stt)}")
    return [by_stt[n] for n in range(1, EXPECTED_COUNT + 1)]


def has_kanji(text: str) -> bool:
    return bool(re.search(r"[\u3400-\u9fff々]", text))


def ruby_word(word: str, reading: str) -> str:
    if not reading or reading == word or not has_kanji(word):
        return f'<span lang="ja">{html.escape(word)}</span>'
    return (
        f'<ruby lang="ja">{html.escape(word)}'
        f"<rt>{html.escape(reading)}</rt></ruby>"
    )


def chunk_jumps(total: int, size: int = 30) -> list[tuple[int, int]]:
    jumps = []
    start = 1
    while start <= total:
        end = min(start + size - 1, total)
        jumps.append((start, end))
        start = end + 1
    return jumps


def build_html(items: list[dict], release: str) -> str:
    jumps = chunk_jumps(len(items), 30)
    jump_html = " ".join(f'<a href="#c{a}">{a}–{b}</a>' for a, b in jumps)
    sections = []
    for item in items:
        stt = item["stt"]
        lemma_html = ruby_word(item["lemma_jp"], item["reading"])
        lemma_plain = html.escape(item["lemma_jp"])
        reading_plain = html.escape(item["reading"])
        hv = html.escape(item["han_viet"])
        meaning = html.escape(item["meaning_vi"])
        xh = item["xh"]
        sections.append(
            f'<section id="c{stt}" class="entry" data-item-id="{item["id"]}">'
            f'<div class="no">{stt}.</div>'
            f'<div class="body">'
            f'<div class="lemma">{lemma_html}'
            f'<span class="lemma-plain" lang="ja" aria-hidden="true">{lemma_plain}</span>'
            f'<span class="reading">{reading_plain}</span>'
            f'<span class="xh" title="Độ xuất hiện / trọng số trong list">XH {xh}</span>'
            f"</div>"
            f'<div class="meaning">'
            f'<span class="hv">{hv}</span>'
            f'<span class="sep" aria-hidden="true"> · </span>'
            f'<span class="vi">{meaning}</span>'
            f"</div></div></section>"
        )

    return f"""<!doctype html>
<html lang="vi">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
  <meta name="theme-color" content="#0b1729">
  <script src="./theme.js?v={release}"></script>
  <link rel="stylesheet" href="./theme.css?v={release}">
  <link rel="icon" type="image/svg+xml" href="./icon.svg">
  <title>Ngày 1 - Danh sách Kanji · Ôn tủ trước thi</title>
  <style>
* {{box-sizing:border-box}}
html{{background:var(--bg)}}
body{{font:15.5px/1.52 system-ui,sans-serif;color:var(--text);max-width:1120px;margin:0 auto;background:var(--bg);padding:0 20px calc(32px + env(safe-area-inset-bottom))}}
[lang=ja]{{font-family:"Hiragino Sans","Yu Gothic",sans-serif}}
rt{{font-size:.61em;font-weight:400}}
.review-header{{position:sticky;top:0;z-index:10;background:var(--bg);border-bottom:1px solid var(--line);padding:calc(10px + env(safe-area-inset-top)) 0 12px;margin-bottom:20px}}
.review-title-row{{display:flex;align-items:center;justify-content:space-between;gap:12px}}.review-quick{{display:inline-flex;align-items:center;justify-content:center;min-height:44px;padding:10px 16px;border-radius:999px;background:var(--accent);color:var(--bg);font-size:14px;font-weight:750;text-decoration:none;white-space:nowrap;flex-shrink:0}}
.review-back{{display:inline-flex;align-items:center;min-height:44px;color:var(--accent);text-decoration:none;font-size:14px}}
.review-header h1{{font-size:26px;line-height:1.3;margin:2px 0 8px}}
.review-header p{{color:var(--muted);font-size:13px;line-height:1.6;margin:0 0 12px}}
.review-jumps{{display:flex;gap:8px;overflow-x:auto;padding-bottom:4px;margin:0}}
.review-jumps a{{flex-shrink:0;display:inline-flex;align-items:center;justify-content:center;min-height:36px;border:1px solid var(--line);border-radius:999px;padding:5px 12px;background:var(--card);color:var(--text);text-decoration:none;font-size:13px}}
a:focus-visible{{outline:2px solid var(--accent);outline-offset:3px}}
.entry{{display:grid;grid-template-columns:42px minmax(0,1fr);gap:8px;padding:14px 14px;margin:0 0 10px;border:1px solid var(--line);border-radius:16px;background:var(--card);scroll-margin-top:calc(var(--review-header-height,220px) + 12px)}}
.entry:target{{border-color:var(--accent)}}
.no{{font-weight:700;color:var(--muted);font-variant-numeric:tabular-nums}}
.lemma{{display:flex;flex-wrap:wrap;align-items:baseline;gap:8px 12px;line-height:2}}
.lemma [lang=ja],.lemma ruby{{font-size:1.25em;font-weight:700}}
.reading{{color:var(--muted);font-size:.95em}}
.xh{{display:inline-flex;align-items:center;min-height:24px;padding:2px 8px;border-radius:999px;background:var(--green-bg);color:var(--green);font-size:12px;font-weight:700}}
.meaning{{margin-top:4px;color:var(--text);font-size:.98em;line-height:1.55}}
.meaning .hv{{font-weight:650;color:var(--accent)}}
.meaning .sep{{color:var(--muted)}}
.meaning .vi{{color:var(--text)}}
@media(max-width:600px){{body{{padding-left:12px;padding-right:12px}}.review-header h1{{font-size:23px}}.entry{{grid-template-columns:32px minmax(0,1fr);padding:12px 10px}}.lemma [lang=ja],.lemma ruby{{font-size:1.15em}}}}
@media screen and (min-width:900px){{
  body{{max-width:860px;padding-left:28px;padding-right:28px;font-size:19px;line-height:1.65}}
  .review-header h1{{font-size:32px}}
  .review-header p{{font-size:14px}}
  .entry{{padding:18px 20px;margin-bottom:14px;border-radius:20px}}
  .lemma [lang=ja],.lemma ruby{{font-size:1.35em}}
  .meaning{{font-size:1.05em}}
}}
@media print{{
  html,body{{background:white;color:black}}
  .review-header{{position:static;border:0;padding:0}}
  .review-back,.review-jumps{{display:none}}
  .entry{{background:white;border-color:#ccc;padding:8px;margin-bottom:8px}}
  .xh{{background:#eee;color:#15594d}}
  .no,.reading{{color:#333}}
}}
@page{{size:A4;margin:8mm}}
  </style>
  <link rel="stylesheet" href="./exam-kanji-day-1-list.css?v={release}">
  <link rel="stylesheet" href="./exam-prep-list-stats.css?v={release}">
  <script src="./register-sw.js" defer></script>
  <link rel="stylesheet" href="./exam-review-header.css?v={release}-compact-1">
  <script src="./exam-review-header.js?v={release}-compact-1" defer></script>
  <link rel="stylesheet" href="./exam-summary-view.css?v={release}-summary-1">
  <script type="module" src="./exam-summary-view.js?v={release}-summary-1"></script>
</head>
<body>
  <header class="review-header">
    <a class="review-back" href="./study.html">← Tài liệu ôn tập N3</a>
    <div class="review-title-row"><h1>Ngày 1 - Danh sách Kanji</h1><a class="review-quick" href="./exam-kanji-day-1.html">Trắc nghiệm →</a></div>
    <p>Ôn tủ trước thi · {len(items)} mục Kanji N3 trúng tủ<br>Từ · cách đọc · Hán Việt · nghĩa tiếng Việt · cột XH theo tài liệu nguồn.</p>
    <div class="filter-bar" role="toolbar" aria-label="Lọc danh sách">
      <button type="button" class="filter-chip is-active" data-filter="all">Tất cả</button>
      <button type="button" class="filter-chip" data-filter="trong-diem">Trọng điểm</button>
    </div>
    <nav class="review-jumps" aria-label="Tới nhóm chữ">{jump_html}</nav>
  </header>
  <main aria-label="{len(items)} mục Ngày 1 - Danh sách Kanji">
{"".join(sections)}
  </main>
  <script type="module" src="./exam-kanji-day-1-list.js?v={release}"></script>
</body>
</html>
"""


def read_release() -> str:
    text = (ROOT / "release.js").read_text(encoding="utf-8")
    m = re.search(r"RELEASE = '(\d+)'", text)
    if not m:
        raise SystemExit("Cannot parse RELEASE")
    return m.group(1)


def main() -> None:
    pdf = find_pdf()
    items = parse_items(pdf)
    release = read_release()
    doc = {
        "schema_version": "1.0",
        "document_id": "kanji-day-1-list",
        "type": "kanji",
        "level": "N3",
        "source_file": SOURCE_NAME,
        "source_path": "study-materials/" + SOURCE_NAME,
        "title": "Ngày 1 - Danh sách Kanji (282 mục trúng tủ)",
        "page_count": len(PdfReader(str(pdf)).pages),
        "item_count": len(items),
        "expected_item_count": EXPECTED_COUNT,
        "content_source": "pdf_text_extract",
        "produced_at": datetime.now(timezone.utc).isoformat(),
        "producer": "scripts/build-kanji-day-1-list.py",
        "status": "verified",
        "needs_verify_count": sum(1 for i in items if i.get("needs_verify")),
        "notes": [
            "Extract từ PDF đáp án Kanji ôn tủ ngày 1.",
            "File tên 300 nhưng nội dung PDF ghi 282 mục — giữ đúng 282.",
            "Hán Việt lấy từ cột HV trong PDF (IN HOA).",
            "Chuẩn hóa Kangxi radical → kanji Nhật (kèm 黑→黒).",
            "HTML review: exam-kanji-day-1-list.html.",
        ],
        "items": items,
    }
    out_json = ROOT / "study-data" / "kanji-day-1-list.json"
    out_json.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    out_html = ROOT / "exam-kanji-day-1-list.html"
    out_html.write_text(build_html(items, release), encoding="utf-8")
    print(f"wrote {out_json} ({len(items)} items)")
    print(f"wrote {out_html}")


if __name__ == "__main__":
    main()

