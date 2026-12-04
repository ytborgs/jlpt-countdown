#!/usr/bin/env python3
"""Build Day 3 synonym list (100 pairs) from the local answer PDF."""
from __future__ import annotations

import html
import json
import os
import re
from datetime import datetime, timezone
from pathlib import Path

from pypdf import PdfReader

ROOT = Path(__file__).resolve().parent.parent
SOURCE_NAME = "100 CÂU ĐỒNG NGHĨA TRÚNG TỦ JLPT 2026.pdf"
EXPECTED_COUNT = 100
KANJI_RE = re.compile(r"[\u3400-\u9fff々]")
EXTRA_HV_PATH = ROOT / "scripts" / "data" / "hanviet-chars-extra.json"
HV_CORRECTIONS = {
    "希": "HY",
    "坂": "BẢN",
}
ITEM_LINE_RE = re.compile(
    r"^(\d{1,3})\.\s*(.+?)\s*[＝=]\s*(.+?)\s*[:：]\s*(.+?)\s*$"
)


def resolve_pdf_dir() -> Path:
    env = os.environ.get("N3_SYNONYM_DAY3_PDF_DIR", "").strip()
    candidates = []
    if env:
        candidates.append(Path(env).expanduser())
    candidates.append(ROOT / "study-materials" / "synonym-day-3")
    for path in candidates:
        if path.is_dir() and any(path.glob("*.pdf")):
            return path
    raise SystemExit("Missing synonym day-3 PDF dir. Set N3_SYNONYM_DAY3_PDF_DIR")


def find_pdf() -> Path:
    pdf_dir = resolve_pdf_dir()
    hits = sorted(pdf_dir.glob("*.pdf"))
    preferred = [p for p in hits if "100" in p.name]
    pool = preferred or hits
    if not pool:
        raise SystemExit(f"No PDF in {pdf_dir}")
    return pool[0]


def upper_hv(syllable: str) -> str:
    s = syllable.strip().split()[0] if syllable.strip() else ""
    return s.upper() if s else ""


def load_char_hv() -> dict[str, str]:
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
            if hv:
                out[ch] = upper_hv(str(hv))
    for ch, hv in HV_CORRECTIONS.items():
        out[ch] = upper_hv(hv)
    return out


def lemma_han_viet(lemma: str, char_hv: dict[str, str]) -> tuple[str, bool]:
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


def collect_page_fragments(page) -> list[tuple[float, float, str]]:
    parts: list[tuple[float, float, str]] = []

    def visitor(text, cm, tm, font_dict, font_size):  # noqa: ARG001
        if not text:
            return
        parts.append((float(tm[4]), float(tm[5]), text))

    page.extract_text(visitor_text=visitor)
    return parts


def cluster_lines(
    parts: list[tuple[float, float, str]], y_tol: float = 10.0
) -> list[tuple[float, list[tuple[float, str]]]]:
    ordered = sorted(parts, key=lambda row: (-row[1], row[0]))
    lines: list[tuple[float, list[tuple[float, str]]]] = []
    for x, y, text in ordered:
        if lines and abs(lines[-1][0] - y) <= y_tol:
            lines[-1][1].append((x, text))
        else:
            lines.append((y, [(x, text)]))
    out = []
    for y, cells in lines:
        cells.sort(key=lambda cell: cell[0])
        out.append((y, cells))
    return out


def line_text(cells: list[tuple[float, str]]) -> str:
    return "".join(text for _, text in cells).strip()


def find_equals_x(cells: list[tuple[float, str]]) -> float | None:
    cursor = 0
    for x, text in cells:
        idx = text.find("＝")
        if idx < 0:
            idx = text.find("=")
        if idx >= 0:
            return x + idx * 4.0  # approximate; prefer first glyph x
        if "＝" in text or "=" in text:
            return x
        cursor += len(text)
    # fallback: locate by joined text position using first cell x span
    joined = line_text(cells)
    m = re.search(r"[＝=]", joined)
    if not m or not cells:
        return None
    # estimate using proportional x across cells
    target = m.start()
    seen = 0
    for i, (x, text) in enumerate(cells):
        if seen + len(text) > target:
            next_x = cells[i + 1][0] if i + 1 < len(cells) else x + max(len(text), 1) * 12
            frac = (target - seen) / max(len(text), 1)
            return x + (next_x - x) * frac
        seen += len(text)
    return cells[0][0]


def split_cells_by_x(
    cells: list[tuple[float, str]], pivot: float | None
) -> tuple[list[tuple[float, str]], list[tuple[float, str]]]:
    if pivot is None:
        return cells, []
    left, right = [], []
    for x, text in cells:
        (left if x < pivot - 8 else right).append((x, text))
    return left, right


def trim_jp_cells(
    cells: list[tuple[float, str]], target: str, *, drop_number: bool
) -> list[tuple[float, str]]:
    """Keep only fragments that reconstruct the JP side (no meaning gloss)."""
    cleaned: list[tuple[float, str]] = []
    for x, frag in cells:
        piece = frag
        if drop_number:
            piece = re.sub(r"^\d+\.\s*", "", piece)
        piece = piece.replace("＝", "").replace("=", "")
        if "：" in piece or ":" in piece:
            piece = re.split(r"[:：]", piece, maxsplit=1)[0]
        piece = piece.strip()
        if not piece:
            continue
        # Skip pure Vietnamese / latin tails.
        if re.fullmatch(r"[A-Za-zÀ-ỹ0-9\s.,;/'’\-]+", piece):
            continue
        cleaned.append((x, piece))
    joined = "".join(text for _, text in cleaned)
    if target and target in joined:
        # Cut trailing leftovers after the exact target span.
        out: list[tuple[float, str]] = []
        seen = ""
        for x, text in cleaned:
            if target.startswith(seen + text):
                out.append((x, text))
                seen += text
                if seen == target:
                    break
                continue
            # Partial overlap at the end of target.
            need = target[len(seen) :]
            if need and text.startswith(need):
                out.append((x, need))
            break
        if "".join(t for _, t in out) == target:
            return out
    return cleaned


def reading_for_side(
    base: str, furi_cells: list[tuple[float, str]], base_cells: list[tuple[float, str]]
) -> str:
    """Rebuild reading: kana from base + furigana aligned to kanji by x."""
    if not base:
        return ""
    if not KANJI_RE.search(base):
        return base
    # Map each base glyph to an x estimate from fragment cells.
    glyph_x: list[float] = []
    for idx, (x, text) in enumerate(base_cells):
        if not text:
            continue
        next_x = (
            base_cells[idx + 1][0]
            if idx + 1 < len(base_cells)
            else x + max(len(text), 1) * 14
        )
        step = (next_x - x) / max(len(text), 1)
        for i, _ch in enumerate(text):
            glyph_x.append(x + i * step)
    if len(glyph_x) != len(base):
        # Fallback: distribute across side span.
        if base_cells:
            start = base_cells[0][0]
            end = base_cells[-1][0] + max(len(base_cells[-1][1]), 1) * 12
            step = (end - start) / max(len(base), 1)
            glyph_x = [start + i * step for i in range(len(base))]
        else:
            return re.sub(r"[\u3400-\u9fff々]", "", base)

    furi_tokens = [(x, text) for x, text in furi_cells if text.strip()]
    furi_i = 0
    out: list[str] = []
    i = 0
    while i < len(base):
        ch = base[i]
        if not (KANJI_RE.match(ch) or ch == "々"):
            out.append(ch)
            i += 1
            continue
        if furi_i >= len(furi_tokens):
            out.append(ch)
            i += 1
            continue
        # One furigana token may cover one or more consecutive kanji.
        # Split a continuous kanji span when a later kanji is closer to the next token.
        token_x, token = furi_tokens[furi_i]
        i += 1
        while i < len(base) and (KANJI_RE.match(base[i]) or base[i] == "々"):
            if furi_i + 1 < len(furi_tokens):
                next_x = furi_tokens[furi_i + 1][0]
                if abs(glyph_x[i] - next_x) < abs(glyph_x[i] - token_x):
                    break
            i += 1
        out.append(token)
        furi_i += 1
    reading = "".join(out)
    return reading or base


def parse_items(pdf: Path) -> list[dict]:
    reader = PdfReader(str(pdf))
    items: dict[int, dict] = {}
    for page in reader.pages:
        lines = cluster_lines(collect_page_fragments(page))
        for idx, (y, cells) in enumerate(lines):
            text = line_text(cells)
            m = ITEM_LINE_RE.match(text)
            if not m:
                continue
            stt = int(m.group(1))
            if stt < 1 or stt > EXPECTED_COUNT:
                continue
            lemma = m.group(2).strip()
            synonym = m.group(3).strip()
            meaning = m.group(4).strip()
            # Furigana usually sits slightly above the item line.
            furi_cells: list[tuple[float, str]] = []
            for prev_y, prev_cells in lines[max(0, idx - 3) : idx]:
                if 8 <= (prev_y - y) <= 90:
                    prev_text = line_text(prev_cells)
                    if ITEM_LINE_RE.match(prev_text):
                        continue
                    if re.search(r"[A-Za-zÀ-ỹ]|CÂU|ĐỒNG|JLPT|VÔ|DIỆN|FB|YTB", prev_text):
                        continue
                    if re.fullmatch(r"[ぁ-んァ-ンー\s]+", prev_text) or re.search(
                        r"[ぁ-んァ-ン]", prev_text
                    ):
                        furi_cells = prev_cells
            eq_x = find_equals_x(cells)
            left_cells, right_cells = split_cells_by_x(cells, eq_x)
            # Drop leading "N." / equals glyph and anything from the Vietnamese gloss.
            left_base_cells = trim_jp_cells(left_cells, lemma, drop_number=True)
            right_base_cells = trim_jp_cells(right_cells, synonym, drop_number=False)
            left_furi, right_furi = split_cells_by_x(furi_cells, eq_x)
            lemma_reading = reading_for_side(lemma, left_furi, left_base_cells)
            synonym_reading = reading_for_side(synonym, right_furi, right_base_cells)
            reading_suspect = bool(
                (KANJI_RE.search(lemma_reading) and lemma_reading != lemma)
                or (KANJI_RE.search(synonym_reading) and synonym_reading != synonym)
            )
            items[stt] = {
                "id": f"synonym-day-3-{stt:03d}",
                "stt": stt,
                "lemma_jp": lemma,
                "lemma_reading": lemma_reading,
                "synonym_jp": synonym,
                "synonym_reading": synonym_reading,
                "meaning_vi": meaning,
                "source_file": SOURCE_NAME,
                "content_source": "pdf_text_extract",
                "needs_verify": reading_suspect,
            }
            if reading_suspect:
                items[stt]["verify_reason"] = "furigana_align_incomplete"

    missing = [n for n in range(1, EXPECTED_COUNT + 1) if n not in items]
    if missing:
        raise SystemExit(f"Missing STT: {missing}")
    return [items[n] for n in range(1, EXPECTED_COUNT + 1)]


def enrich_han_viet(items: list[dict]) -> None:
    char_hv = load_char_hv()
    for item in items:
        for field, hv_field, flag in (
            ("lemma_jp", "han_viet", "han_viet_needs_verify"),
            ("synonym_jp", "synonym_han_viet", "synonym_han_viet_needs_verify"),
        ):
            hv, incomplete = lemma_han_viet(item[field], char_hv)
            item[hv_field] = hv
            if incomplete and KANJI_RE.search(item[field]):
                item[flag] = True
                item["needs_verify"] = True


def has_kanji(text: str) -> bool:
    return bool(KANJI_RE.search(text))


def ruby_word(word: str, reading: str) -> str:
    # Skip ruby when alignment left kanji inside the reading string.
    if (
        not reading
        or reading == word
        or not has_kanji(word)
        or KANJI_RE.search(reading)
    ):
        return f'<span lang="ja">{html.escape(word)}</span>'
    return (
        f'<ruby lang="ja">{html.escape(word)}'
        f"<rt>{html.escape(reading)}</rt></ruby>"
    )


def chunk_jumps(total: int, size: int = 20) -> list[tuple[int, int]]:
    jumps = []
    start = 1
    while start <= total:
        end = min(start + size - 1, total)
        jumps.append((start, end))
        start = end + 1
    return jumps


def meaning_html(item: dict) -> str:
    hv = (item.get("han_viet") or "").strip()
    meaning = html.escape(item["meaning_vi"])
    if hv:
        return (
            f'<span class="hv">{html.escape(hv)}</span>'
            f'<span class="sep" aria-hidden="true"> · </span>'
            f'<span class="vi">{meaning}</span>'
        )
    return f'<span class="vi">{meaning}</span>'


def build_html(items: list[dict]) -> str:
    release = "63"
    release_path = ROOT / "release.js"
    if release_path.exists():
        m = re.search(r"RELEASE = '(\d+)'", release_path.read_text(encoding="utf-8"))
        if m:
            release = m.group(1)
    jumps = chunk_jumps(len(items), 20)
    jump_html = " ".join(f'<a href="#c{a}">{a}–{b}</a>' for a, b in jumps)
    sections = []
    for item in items:
        stt = item["stt"]
        left = ruby_word(item["lemma_jp"], item["lemma_reading"])
        right = ruby_word(item["synonym_jp"], item["synonym_reading"])
        plain_pair = (
            '<div class="lemma-plain-pair" lang="ja" aria-hidden="true">'
            + html.escape(item["lemma_jp"]) + " ＝ " + html.escape(item["synonym_jp"])
            + "</div>"
            if KANJI_RE.search(item["lemma_jp"] + item["synonym_jp"]) else ""
        )
        reading_bits = []
        if item["lemma_reading"] and item["lemma_reading"] != item["lemma_jp"]:
            reading_bits.append(html.escape(item["lemma_reading"]))
        if item["synonym_reading"] and item["synonym_reading"] != item["synonym_jp"]:
            reading_bits.append(html.escape(item["synonym_reading"]))
        reading_html = (
            f'<span class="reading">{" ＝ ".join(reading_bits)}</span>'
            if reading_bits
            else ""
        )
        sections.append(
            f'<section id="c{stt}" class="entry" data-item-id="{item["id"]}">'
            f'<div class="no">{stt}.</div>'
            f'<div class="body">'
            f'<div class="lemma">{left}'
            f'<span class="eq" aria-hidden="true">＝</span>{right}'
            f"{reading_html}"
            f"</div>"
            f"{plain_pair}"
            f'<div class="meaning">{meaning_html(item)}</div>'
            f"</div></section>"
        )
    body = "\n".join(sections)
    return f"""<!doctype html>
<html lang="vi">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
  <meta name="theme-color" content="#0b1729">
  <script src="./theme.js?v={release}"></script>
  <link rel="stylesheet" href="./theme.css?v={release}">
  <link rel="icon" type="image/svg+xml" href="./icon.svg">
  <title>Ngày 3 - 100 câu đồng nghĩa · Ôn tủ trước thi</title>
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
.eq{{color:var(--muted);font-weight:700}}
.reading{{color:var(--muted);font-size:.95em}}
.meaning{{margin-top:4px;color:var(--text);font-size:.98em;line-height:1.55}}
.meaning .hv{{font-weight:650;color:var(--accent)}}
.meaning .sep{{color:var(--muted)}}
.meaning .vi{{color:var(--text)}}
@media(max-width:600px){{body{{padding-left:12px;padding-right:12px}}.review-header h1{{font-size:23px}}.entry{{grid-template-columns:32px minmax(0,1fr);padding:12px 10px}}.lemma [lang=ja],.lemma ruby{{font-size:1.15em}}}}
@media print{{
  html,body{{background:white;color:black}}
  .review-header{{position:static;border:0;padding:0}}
  .review-back,.review-jumps{{display:none}}
  .entry{{background:white;border-color:#ccc;padding:8px;margin-bottom:8px}}
  .no,.reading,.eq{{color:#333}}
}}
@page{{size:A4;margin:8mm}}
  </style>
  <link rel="stylesheet" href="./exam-synonym-day-3.css?v={release}-plain-2">
  <link rel="stylesheet" href="./exam-prep-list-stats.css?v={release}">
  <script type="module" src="./exam-synonym-day-3.js"></script>
  <script src="./register-sw.js" defer></script>
  <link rel="stylesheet" href="./exam-review-header.css?v={release}-compact-1">
  <script src="./exam-review-header.js?v={release}-compact-1" defer></script>
  <link rel="stylesheet" href="./exam-summary-view.css?v={release}-summary-1">
  <script type="module" src="./exam-summary-view.js?v={release}-summary-1"></script>
</head>
<body>
  <header class="review-header">
    <a class="review-back" href="./study.html">← Tài liệu ôn tập N3</a>
    <div class="review-title-row" style="display:flex;align-items:center;justify-content:space-between;gap:12px"><h1 style="margin:2px 0 8px">Ngày 3 - 100 câu đồng nghĩa</h1><a class="review-quick" href="./exam-synonym-day-3-quiz.html" style="display:inline-flex;align-items:center;justify-content:center;min-height:44px;padding:10px 16px;border-radius:999px;background:var(--accent);color:var(--bg);font-size:14px;font-weight:750;text-decoration:none;white-space:nowrap;flex-shrink:0">Trắc nghiệm →</a></div>
    <p>Ôn tủ trước thi · 100 cặp đồng nghĩa N3 trúng tủ<br>Từ · đồng nghĩa · cách đọc · Hán Việt · nghĩa tiếng Việt.</p>
    <div class="filter-bar" role="toolbar" aria-label="Lọc danh sách">
      <button type="button" class="filter-chip is-active" data-filter="all">Tất cả</button>
      <button type="button" class="filter-chip" data-filter="trong-diem">Trọng điểm</button>
    </div>
    <nav class="review-jumps" aria-label="Tới nhóm câu">{jump_html}</nav>
  </header>
  <main aria-label="100 câu đồng nghĩa Ngày 3">
{body}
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



# Curated linguistic corrections: keep source IDs and provenance.
LEARNING_CORRECTIONS = json.loads(r'''[
  {
    "stt": 1,
    "jp": "全部売れる",
    "reading": "ぜんぶうれる",
    "reason": "全部切れる không diễn đạt bán hết."
  },
  {
    "stt": 9,
    "reading": "もっともよい",
    "reason": "Bổ sung cách đọc đầy đủ."
  },
  {
    "stt": 14,
    "reading": "よくないところ",
    "reason": "Bổ sung cách đọc đầy đủ."
  },
  {
    "stt": 46,
    "reading": "なにもかえない",
    "reason": "Sửa lỗi đọc 何も."
  },
  {
    "stt": 60,
    "reading": "ほんとうだとおもう",
    "reason": "Bổ sung cách đọc đầy đủ."
  },
  {
    "stt": 64,
    "reading": "おおすぎてのこる",
    "reason": "Sửa cách đọc 多すぎて残る."
  },
  {
    "stt": 65,
    "reading": "ざんねんだとおもう",
    "reason": "Bổ sung cách đọc đầy đủ."
  },
  {
    "stt": 68,
    "reading": "べんきょうする",
    "reason": "Bổ sung cách đọc đầy đủ."
  },
  {
    "stt": 70,
    "reading": "あとのべつのひにやることになった",
    "reason": "Bổ sung cách đọc đầy đủ."
  },
  {
    "stt": 72,
    "reading": "ほんとうではないとおもっている",
    "reason": "Bổ sung cách đọc đầy đủ."
  },
  {
    "stt": 73,
    "reading": "つかれる",
    "reason": "Bổ sung cách đọc đầy đủ."
  },
  {
    "stt": 94,
    "reading": "もういちどやる",
    "reason": "Bổ sung cách đọc đầy đủ."
  },
  {
    "stt": 100,
    "reading": "はやくかえる",
    "reason": "Bổ sung cách đọc đầy đủ."
  },
  {
    "stt": 55,
    "meaning": "Chạy, chạy nhanh",
    "reason": "Không mặc định mang nghĩa chạy trốn."
  }
]''')

def apply_learning_corrections(items: list[dict]) -> None:
    by_number = {row["stt"]: row for row in items}
    for fix in LEARNING_CORRECTIONS:
        row = by_number[fix["stt"]]
        row["learning_correction"] = {"source": "linguistic_review", "reason_vi": fix["reason"], "original": {"jp": row["synonym_jp"], "reading": row["synonym_reading"], "meaning": row["meaning_vi"]}}
        for source, target in (("jp", "synonym_jp"), ("reading", "synonym_reading"), ("meaning", "meaning_vi")):
            if source in fix:
                row[target] = fix[source]


def main() -> None:
    pdf = find_pdf()
    items = parse_items(pdf)
    apply_learning_corrections(items)
    enrich_han_viet(items)
    hv_ok = sum(1 for i in items if i.get("han_viet"))
    hv_miss = sum(1 for i in items if i.get("han_viet_needs_verify"))
    doc = {
        "schema_version": "1.0",
        "document_id": "synonym-day-3",
        "type": "vocab",
        "level": "N3",
        "source_file": SOURCE_NAME,
        "source_path": "study-materials/" + SOURCE_NAME,
        "title": "Ngày 3 - 100 câu đồng nghĩa",
        "page_count": len(PdfReader(str(pdf)).pages),
        "item_count": len(items),
        "expected_item_count": EXPECTED_COUNT,
        "content_source": "pdf_text_extract",
        "produced_at": datetime.now(timezone.utc).isoformat(),
        "producer": "scripts/build-synonym-day-3.py",
        "status": "verified",
        "needs_verify_count": sum(1 for i in items if i.get("needs_verify")),
        "notes": [
            "Extract từ PDF 100 câu đồng nghĩa ôn tủ ngày 3 (text + tọa độ furigana).",
            "Không gán official JLPT; không đưa branding nguồn vào HTML/JSON.",
            f"HV lemma có dữ liệu: {hv_ok}/{EXPECTED_COUNT}; incomplete: {hv_miss}.",
            "HTML review: exam-synonym-day-3.html.",
        ],
        "items": items,
    }
    out_json = ROOT / "study-data" / "synonym-day-3.json"
    out_json.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    out_html = ROOT / "exam-synonym-day-3.html"
    out_html.write_text(build_html(items), encoding="utf-8")
    print(f"wrote {out_json} ({len(items)} items)")
    print(f"wrote {out_html}")
    print("sample:", items[0]["lemma_jp"], "=", items[0]["synonym_jp"], items[0]["meaning_vi"])
    print("reading:", items[0]["lemma_reading"], "/", items[0]["synonym_reading"])


if __name__ == "__main__":
    main()

