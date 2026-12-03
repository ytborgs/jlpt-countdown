#!/usr/bin/env python3
"""Inject data-item-id + filter toolbar into Day 1–3 list HTML (no PDF rebuild)."""
from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

FILTER_BAR = """
    <div class="filter-bar" role="toolbar" aria-label="Lọc danh sách">
      <button type="button" class="filter-chip is-active" data-filter="all">Tất cả</button>
      <button type="button" class="filter-chip" data-filter="trong-diem">Trọng điểm</button>
    </div>
"""

PATCHES = (
    ("study-data/kanji-day-1-list.json", "exam-kanji-day-1-list.html"),
    ("study-data/vocab-day-2.json", "exam-vocab-day-2.html"),
    ("study-data/synonym-day-3.json", "exam-synonym-day-3.html"),
)


def main() -> None:
    for data_name, html_name in PATCHES:
        items = json.loads((ROOT / data_name).read_text(encoding="utf-8"))["items"]
        html_path = ROOT / html_name
        text = html_path.read_text(encoding="utf-8")
        for item in items:
            stt = item["stt"]
            iid = item["id"]
            old = f'<section id="c{stt}" class="entry">'
            new = f'<section id="c{stt}" class="entry" data-item-id="{iid}">'
            if new in text:
                continue
            if old not in text:
                raise SystemExit(f"{html_name}: missing {old!r}")
            text = text.replace(old, new, 1)
        if 'class="filter-bar"' not in text:
            text = text.replace(
                '<nav class="review-jumps"',
                FILTER_BAR + '    <nav class="review-jumps"',
                1,
            )
        css_link = re.search(rf'<link rel="stylesheet" href="[.]/({html_name.replace(".html","")}[.]css)', text)
        stats_css = '<link rel="stylesheet" href="./exam-prep-list-stats.css?v='
        release = re.search(r"theme[.]css\?v=(\d+)", text)
        rel = release.group(1) if release else "70"
        if "exam-prep-list-stats.css" not in text:
            insert = f'  <link rel="stylesheet" href="./exam-prep-list-stats.css?v={rel}">\n'
            text = text.replace("  <script src=\"./register-sw.js\"", insert + '  <script src="./register-sw.js"', 1)
        html_path.write_text(text, encoding="utf-8")
        print(f"patched {html_name}")


if __name__ == "__main__":
    main()