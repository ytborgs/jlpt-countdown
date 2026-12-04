#!/usr/bin/env python3
"""Extract 540 vocab from the day-2 answer PDF and build the review HTML."""
from __future__ import annotations

import html
import json
import os
import re
from datetime import datetime, timezone
from pathlib import Path

from pypdf import PdfReader

ROOT = Path(__file__).resolve().parent.parent
SOURCE_NAME = "ĐÁP ÁN 540 TỪ VỰNG N3 TRÚNG TỦ - CHỐNG LIỆT.pdf"


def resolve_pdf_dir() -> Path:
    env = os.environ.get("N3_VOCAB_DAY2_PDF_DIR", "").strip()
    candidates = []
    if env:
        candidates.append(Path(env).expanduser())
    candidates.append(ROOT / "study-materials" / "vocab-day-2")
    for path in candidates:
        if path.is_dir() and any(path.glob("*.pdf")):
            return path
    raise SystemExit("Missing vocab day-2 PDF dir. Set N3_VOCAB_DAY2_PDF_DIR")
# PDF prints the lemma again in the reading column for #370.
READING_FIXES = {370: "たてる"}
KANJI_RE = re.compile(r"[\u3400-\u9fff々]")
EXTRA_HV_PATH = ROOT / "scripts" / "data" / "hanviet-chars-extra.json"


def upper_hv(syllable: str) -> str:
    """Normalize one HV syllable to FULL UPPERCASE (N3 / exam-prep rule)."""
    s = syllable.strip()
    if not s:
        return ""
    # Single-char dictionaries sometimes append gloss words ("NIỆM Ý").
    s = s.split()[0]
    return s.upper()


# Overrides for known-bad / incomplete entries in study-data/kanji.json.
HV_CORRECTIONS = {
    "希": "HY",
    "坂": "BẢN",
}


def load_char_hv() -> dict[str, str]:
    """Char → Hán Việt (UPPERCASE). kanji.json < extra map < corrections."""
    out: dict[str, str] = {}
    kanji_path = ROOT / "study-data" / "kanji.json"
    if kanji_path.exists():
        raw = json.loads(kanji_path.read_text(encoding="utf-8"))
        rows = raw["items"] if isinstance(raw, dict) else raw
        for row in rows:
            ch = row.get("kanji_jp") or row.get("character") or row.get("kanji")
            hv = row.get("han_viet")
            if ch and len(ch) == 1 and hv:
                out[ch] = upper_hv(str(hv))
    if EXTRA_HV_PATH.exists():
        extra = json.loads(EXTRA_HV_PATH.read_text(encoding="utf-8"))
        for ch, hv in extra.items():
            if not hv:
                continue
            out[ch] = upper_hv(str(hv))
    for ch, hv in HV_CORRECTIONS.items():
        out[ch] = upper_hv(hv)
    return out


def lemma_han_viet(lemma: str, char_hv: dict[str, str]) -> tuple[str, bool]:
    """Build word-level HV from kanji chars. Returns (hv, incomplete)."""
    parts = [p.strip() for p in re.split(r"\s*/\s*", lemma) if p.strip()]
    if len(parts) > 1:
        pieces = []
        incomplete = False
        for part in parts:
            hv, miss = lemma_han_viet(part, char_hv)
            if hv:
                pieces.append(hv)
            incomplete = incomplete or miss or not hv
        return " / ".join(pieces), incomplete

    syllables: list[str] = []
    incomplete = False
    prev = ""
    saw_kanji = False
    for ch in lemma:
        if ch == "々":
            if prev:
                syllables.append(prev)
            else:
                incomplete = True
            continue
        if not KANJI_RE.match(ch):
            continue
        saw_kanji = True
        hv = char_hv.get(ch, "")
        if not hv:
            incomplete = True
            continue
        prev = hv
        syllables.append(hv)
    if not saw_kanji:
        return "", False
    return " ".join(syllables), incomplete or not syllables


def enrich_han_viet(items: list[dict]) -> None:
    char_hv = load_char_hv()
    for item in items:
        hv, incomplete = lemma_han_viet(item["lemma_jp"], char_hv)
        item["han_viet"] = hv
        if incomplete and KANJI_RE.search(item["lemma_jp"]):
            item["han_viet_needs_verify"] = True
            item["needs_verify"] = True


def find_pdf() -> Path:
    pdf_dir = resolve_pdf_dir()
    hits = sorted(pdf_dir.glob("*.pdf"))
    if not hits:
        raise SystemExit(f"No PDF in {pdf_dir}")
    return hits[0]


def parse_items(pdf: Path) -> list[dict]:
    reader = PdfReader(str(pdf))
    lines: list[str] = []
    for page in reader.pages:
        text = page.extract_text() or ""
        lines.extend(line.strip() for line in text.splitlines() if line.strip())

    items: list[dict] = []
    for line in lines:
        m = re.match(r"^(\d+)\s+(.+)$", line)
        if not m:
            continue
        stt = int(m.group(1))
        if stt < 1 or stt > 540:
            continue
        rest = m.group(2).strip()
        m2 = re.match(r"^(.+?)\s+(\d+)\s*$", rest)
        if not m2:
            continue
        body, xh = m2.group(1).strip(), int(m2.group(2))
        m3 = re.match(
            r"^(\S+(?:\s*/\s*\S+)?)\s+([ぁ-んァ-ンー／/\s\S]+?)\s+(.+)$",
            body,
        )
        if not m3:
            # lemma duplicated as "reading" (kanji) — still keep meaning/xh
            parts = body.rsplit(" ", 1)
            if len(parts) != 2:
                raise SystemExit(f"Cannot parse #{stt}: {body!r}")
            lemma, meaning = parts[0], parts[1]
            # try "lemma lemma meaning"
            bits = body.split()
            if len(bits) >= 3 and bits[0] == bits[1]:
                lemma, reading, meaning = bits[0], bits[0], " ".join(bits[2:])
            else:
                raise SystemExit(f"Cannot parse #{stt}: {body!r}")
        else:
            lemma = m3.group(1).strip()
            reading = re.sub(r"\s+", "", m3.group(2).strip())
            meaning = m3.group(3).strip()

        if stt in READING_FIXES:
            reading = READING_FIXES[stt]

        items.append(
            {
                "id": f"vocab-day-2-{stt:03d}",
                "stt": stt,
                "lemma_jp": lemma,
                "reading": reading,
                "meaning_vi": meaning,
                "xh": xh,
                "source_file": SOURCE_NAME,
                "content_source": "pdf_text_extract",
                "needs_verify": stt in READING_FIXES,
            }
        )

    by_stt = {item["stt"]: item for item in items}
    missing = [n for n in range(1, 541) if n not in by_stt]
    if missing:
        raise SystemExit(f"Missing STT: {missing}")
    return [by_stt[n] for n in range(1, 541)]


def has_kanji(text: str) -> bool:
    return bool(re.search(r"[\u3400-\u9fff々]", text))


def ruby_phrase(lemma: str, reading: str) -> str:
    """Render lemma with ruby when readings align 1:1 across '/' pairs."""
    lemma_parts = [p.strip() for p in re.split(r"\s*/\s*", lemma)]
    reading_parts = [p.strip() for p in re.split(r"\s*/\s*", reading)]
    if len(lemma_parts) == len(reading_parts) and len(lemma_parts) > 1:
        return " / ".join(
            ruby_word(w, r) for w, r in zip(lemma_parts, reading_parts)
        )
    return ruby_word(lemma, reading)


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


def build_html(items: list[dict]) -> str:
    release_path = ROOT / "release.js"
    release_match = re.search(r"RELEASE = '(\d+)'", release_path.read_text(encoding="utf-8"))
    if not release_match:
        raise ValueError("Cannot determine asset release from release.js")
    release = release_match.group(1)
    jumps = chunk_jumps(len(items), 30)
    jump_html = " ".join(
        f'<a href="#c{a}">{a}–{b}</a>' for a, b in jumps
    )
    sections = []
    for item in items:
        stt = item["stt"]
        lemma_html = ruby_phrase(item["lemma_jp"], item["reading"])
        lemma_plain = (
            f'<span class="lemma-plain" lang="ja" aria-hidden="true">{html.escape(item["lemma_jp"])}</span>'
            if has_kanji(item["lemma_jp"]) else ""
        )
        reading_html = (
            f'<span class="reading">{html.escape(item["reading"])}</span>'
            if item["reading"] and item["reading"] != item["lemma_jp"] else ""
        )
        hv = (item.get("han_viet") or "").strip()
        meaning = html.escape(item["meaning_vi"])
        if hv:
            meaning_html = (
                f'<span class="hv">{html.escape(hv)}</span>'
                f'<span class="sep" aria-hidden="true"> · </span>'
                f'<span class="vi">{meaning}</span>'
            )
        else:
            meaning_html = f'<span class="vi">{meaning}</span>'
        xh = item["xh"]
        sections.append(
            f'<section id="c{stt}" class="entry" data-item-id="{item["id"]}">'
            f'<div class="no">{stt}.</div>'
            f'<div class="body">'
            f'<div class="lemma"><span class="lemma-words">{lemma_html}'
            f'{lemma_plain}'
            f'{reading_html}</span>'
            f'<span class="xh" title="Độ xuất hiện / trọng số trong list">XH {xh}</span>'
            f"</div>"
            f'<div class="meaning">{meaning_html}</div>'
            f"</div></section>"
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
  <title>Ngày 2 - Danh sách từ vựng · Ôn tủ trước thi</title>
  <style>
* {{box-sizing:border-box}}
html{{background:var(--bg)}}
body{{font:15.5px/1.52 system-ui,sans-serif;color:var(--text);max-width:1120px;margin:0 auto;background:var(--bg);padding:0 20px calc(32px + env(safe-area-inset-bottom))}}
[lang=ja]{{font-family:"Hiragino Sans","Yu Gothic",sans-serif}}
rt{{font-size:.61em;font-weight:400}}
.review-header{{position:sticky;top:0;z-index:10;background:var(--bg);border-bottom:1px solid var(--line);padding:calc(10px + env(safe-area-inset-top)) 0 12px;margin-bottom:20px}}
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
  <link rel="stylesheet" href="./exam-vocab-day-2.css?v={release}-plain-2">
  <link rel="stylesheet" href="./exam-prep-list-stats.css?v={release}">
  <script type="module" src="./exam-vocab-day-2.js"></script>
  <script src="./register-sw.js" defer></script>
  <link rel="stylesheet" href="./exam-review-header.css?v={release}-compact-1">
  <script src="./exam-review-header.js?v={release}-compact-1" defer></script>
  <link rel="stylesheet" href="./exam-summary-view.css?v={release}-summary-2">
  <script type="module" src="./exam-summary-view.js?v={release}-summary-2"></script>
</head>
<body>
  <header class="review-header">
    <a class="review-back" href="./study.html">← Tài liệu ôn tập N3</a>
    <h1>Ngày 2 - Danh sách từ vựng</h1>
    <p>Ôn tủ trước thi · 540 từ vựng N3 trúng tủ<br>Từ · cách đọc · Hán Việt · nghĩa tiếng Việt · cột XH theo tài liệu nguồn.</p>
    <div class="filter-bar" role="toolbar" aria-label="Lọc danh sách">
      <button type="button" class="filter-chip is-active" data-filter="all">Tất cả</button>
      <button type="button" class="filter-chip" data-filter="trong-diem">Trọng điểm</button>
    </div>
    <nav class="review-jumps" aria-label="Tới nhóm từ">{jump_html}</nav>
  </header>
  <main aria-label="540 từ Ngày 2 - Danh sách từ vựng">
{"".join(sections)}
  </main>
  <script>
  (() => {{
    const header = document.querySelector('.review-header');
    if (!header) return;
    const sync = () => document.documentElement.style.setProperty('--review-header-height', header.offsetHeight + 'px');
    sync();
    window.addEventListener('resize', sync);
  }})();
  </script>
</body>
</html>
"""


def main() -> None:
    pdf = find_pdf()
    items = parse_items(pdf)
    enrich_han_viet(items)
    hv_ok = sum(1 for i in items if i.get("han_viet"))
    hv_miss = sum(1 for i in items if i.get("han_viet_needs_verify"))
    doc = {
        "schema_version": "1.0",
        "document_id": "vocab-day-2",
        "type": "vocab",
        "level": "N3",
        "source_file": SOURCE_NAME,
        "source_path": "study-materials/" + SOURCE_NAME,
        "title": "Ngày 2 - Danh sách từ vựng (540 từ trúng tủ)",
        "page_count": len(PdfReader(str(pdf)).pages),
        "item_count": len(items),
        "expected_item_count": 540,
        "content_source": "pdf_text_extract",
        "produced_at": datetime.now(timezone.utc).isoformat(),
        "producer": "scripts/build-vocab-day-2.py",
        "status": "verified",
        "needs_verify_count": sum(1 for i in items if i.get("needs_verify")),
        "notes": [
            "Extract từ PDF đáp án 540 từ tài liệu ôn tủ ngày 2.",
            "Cột XH giữ nguyên theo nguồn.",
            "STT 370: reading trong PDF in trùng lemma 建てる → sửa thành たてる (needs_verify).",
            "Hán Việt ghép từ âm từng chữ (kanji.json + scripts/data/hanviet-chars-extra.json); "
            "kokuji không có HV chuẩn bị bỏ qua trong chuỗi.",
            f"HV có dữ liệu: {hv_ok}/540; HV incomplete/needs_verify: {hv_miss}.",
            "HTML review: exam-vocab-day-2.html. Trắc nghiệm: exam-vocab-day-2-quiz.html.",
        ],
        "items": items,
    }
    out_json = ROOT / "study-data" / "vocab-day-2.json"
    out_json.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    out_html = ROOT / "exam-vocab-day-2.html"
    out_html.write_text(build_html(items), encoding="utf-8")
    print(f"wrote {out_json} ({len(items)} items)")
    print(f"wrote {out_html}")


if __name__ == "__main__":
    main()

